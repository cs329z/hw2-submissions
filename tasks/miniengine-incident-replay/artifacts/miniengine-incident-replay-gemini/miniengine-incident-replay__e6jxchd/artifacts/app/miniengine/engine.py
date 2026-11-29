"""
Model engine — wraps the bare-bone CausalLM for serving.

The engine is a "black box" that the scheduler calls into.  It handles:
  1. Model loading and GPU placement (via model.py + safetensors)
  2. Tokenization / detokenization (chat-template aware via AutoTokenizer)
  3. Prefill (prompt → first token + KV cache)
  4. Decode  (previous token + KV cache → next token + updated KV cache)
  5. Token sampling (delegated to sampler.py)

Modes:
  - baseline / batched : per-request KV cache.
        decode_step / batched_decode.
  - paged              : pre-allocated KVMemoryPool + flash_attn varlen,
        with optional torch.compile and CUDA-graph decode.

In paged mode, per-request bookkeeping (page_table, cache_seq_len) lives
inside the engine's ``_paged_state`` dict so the public Request type
stays mode-agnostic.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

import torch
import torch.nn.functional as F

from miniengine.core import Request
from miniengine.kv_memory_pool import KVMemoryPool
from miniengine.model import CausalLM, FlashInferContext, ModelConfig, load_weights
from miniengine.radix_cache import RadixCache, RadixNode
from miniengine.sampler import sample_from_probs, sample_token, sample_token_tensor, sampling_probs

logger = logging.getLogger(__name__)


# Supported attention backends for paged mode.  Each has tradeoffs:
#   flash_attn — battle-tested, fastest in our measurements, but the
#                installed kernel typically requires page_size % 256 == 0.
#   flashinfer — supports small page sizes (e.g. 16, 32), useful when
#                short sequences are common and the per-tail waste of
#                large pages outweighs the launch overhead of more pages.
ATTENTION_BACKENDS = ("flash_attn", "flashinfer")


@dataclass
class _PagedState:
    """Per-request paged-mode bookkeeping, stored inside the engine."""

    page_table: list[int] = field(default_factory=list)
    cache_seq_len: int = 0
    cache_lock_node: RadixNode | None = None
    borrowed_pages: set[int] = field(default_factory=set)


@dataclass
class _SpeculativeState:
    """Per-request draft-model state for speculative decoding."""

    kv_cache: list[tuple[torch.Tensor, torch.Tensor]] | None = None
    cache_len: int = 0


class Engine:
    """Model wrapper supporting baseline / batched / paged decode.

    Three orthogonal opt-in flags layered on top of paged mode:
      ``mode="paged"``        — paged KV pool + flash_attn varlen.
      ``torch_compile=True``  — compile per-layer MLP + RMSNorms.
      ``cuda_graph=True``     — capture decode graph at fixed batch sizes
                                (paged only).
    """

    def __init__(
        self,
        model_path: str,
        dtype: torch.dtype = torch.bfloat16,
        device: str = "cuda",
        mode: str = "paged",
        # ── paged + accelerator flags (additive, all opt-in) ───────────
        torch_compile: bool = False,
        cuda_graph: bool = False,
        page_size: int = 256,
        mem_fraction_static: float | None = None,
        kv_pool_gb: float | None = None,
        activation_reserve_gb: float = 4.0,
        max_position: int = 16384,
        cuda_graph_batch_sizes: list[int] | None = None,
        cuda_graph_max_pages: int = 32,
        attention_backend: str = "flashinfer",
        flashinfer_workspace_mb: int = 128,
        chunk_size: int = 0,
        disable_radix_cache: bool = False,
        speculative_draft_model: str = "",
        speculative_num_draft_tokens: int = 5,
    ):
        if cuda_graph and mode != "paged":
            raise ValueError("cuda_graph requires mode='paged'")
        if attention_backend not in ATTENTION_BACKENDS:
            raise ValueError(
                f"attention_backend must be one of {ATTENTION_BACKENDS}, got {attention_backend!r}"
            )
        self.device = device
        self.dtype = dtype
        self.mode = mode
        self.attention_backend = attention_backend
        self.chunk_size = chunk_size
        self.disable_radix_cache = disable_radix_cache
        self.speculative_draft_model = speculative_draft_model.strip()
        self.speculative_num_draft_tokens = max(1, speculative_num_draft_tokens)
        self.speculative_enabled = False

        from transformers import AutoTokenizer

        # ── Tokenizer (still from HF — it's just a tokenizer) ──────────
        logger.info("Loading tokenizer from %s …", model_path)
        self.tokenizer = AutoTokenizer.from_pretrained(
            model_path, trust_remote_code=True
        )

        # ── Model (bare-bone PyTorch, loaded from safetensors) ──────────
        logger.info("Loading model config from %s …", model_path)
        config = ModelConfig.from_pretrained(model_path)
        logger.info(
            "Config: layers=%d, hidden=%d, heads=%d, kv_heads=%d, head_dim=%d, "
            "intermediate=%d, vocab=%d, tie_embed=%s",
            config.num_hidden_layers,
            config.hidden_size,
            config.num_attention_heads,
            config.num_key_value_heads,
            config.head_dim,
            config.intermediate_size,
            config.vocab_size,
            config.tie_word_embeddings,
        )

        # Build on meta device — load_weights replaces parameters with
        # GPU tensors directly, so we never allocate a CPU fp32 copy.
        with torch.device("meta"):
            self.model = CausalLM(config)
        load_weights(self.model, model_path, dtype=dtype, device=device)
        self.model.eval()
        self._count_target_forward = False
        self.target_forward_count_total = 0
        self._target_model_ref = self.model
        self.model = self._wrap_model_counter(self.model, is_target=True)
        self._draft_forward_count = 0

        # ── Stop tokens ─────────────────────────────────────────────────
        self.stop_token_ids: set[int] = set()
        if self.tokenizer.eos_token_id is not None:
            self.stop_token_ids.add(self.tokenizer.eos_token_id)
        for tok_name in ("eos_token", "pad_token"):
            tid = getattr(self.tokenizer, f"{tok_name}_id", None)
            if tid is not None:
                self.stop_token_ids.add(tid)
        for token_str in ("<|im_end|>", "<|endoftext|>", "<|end|>"):
            tid = self.tokenizer.convert_tokens_to_ids(token_str)
            if tid is not None and tid != self.tokenizer.unk_token_id:
                self.stop_token_ids.add(tid)

        # ── Paged-mode setup (only when mode == "paged") ───────────────
        self.pool: KVMemoryPool | None = None
        self.page_size = page_size
        self.max_position = max_position
        self._kv_pool_caches: list[tuple[torch.Tensor, torch.Tensor]] | None = None
        self._paged_state: dict[str, _PagedState] = {}
        self._fi_workspace: torch.Tensor | None = None
        self._fi_prefill_wrapper = None
        self._fi_decode_wrapper = None
        self.radix_cache: RadixCache | None = None
        # Per-bucket decode wrappers + pre-allocated index buffers for the
        # flashinfer + CUDA-graph path.  Empty when graphs are disabled or
        # attention_backend != "flashinfer".
        self._fi_graph_buffers: dict[int, dict] = {}
        self._fi_graph_wrappers: dict[int, Any] = {}
        self._num_qo_heads = config.num_attention_heads
        self._num_kv_heads = config.num_key_value_heads
        self._head_dim = config.head_dim
        self._spec_states: dict[str, _SpeculativeState] = {}
        self.draft_model: CausalLM | None = None
        self._draft_tokenizer = None
        self._spec_greedy_only_logged = False

        if self.speculative_draft_model:
            logger.info(
                "Loading speculative draft model from %s …",
                self.speculative_draft_model,
            )
            draft_config = ModelConfig.from_pretrained(self.speculative_draft_model)
            if draft_config.vocab_size != config.vocab_size:
                raise ValueError(
                    "Speculative draft model must share tokenizer/vocab with target "
                    f"(target={config.vocab_size}, draft={draft_config.vocab_size})"
                )
            with torch.device("meta"):
                draft_model = CausalLM(draft_config)
            load_weights(
                draft_model,
                self.speculative_draft_model,
                dtype=dtype,
                device=device,
            )
            draft_model.eval()
            self.draft_model = self._wrap_model_counter(draft_model, is_target=False)
            self._draft_tokenizer = AutoTokenizer.from_pretrained(
                self.speculative_draft_model, trust_remote_code=True
            )
            if len(self._draft_tokenizer) != len(self.tokenizer):
                raise ValueError(
                    "Speculative draft tokenizer length differs from target tokenizer "
                    f"({len(self._draft_tokenizer)} vs {len(self.tokenizer)})"
                )
            self.speculative_enabled = True
            logger.info(
                "Speculative decoding enabled (draft=%s, K=%d)",
                self.speculative_draft_model,
                self.speculative_num_draft_tokens,
            )

        if mode == "paged":
            kv_pool_bytes = self._compute_kv_pool_bytes(
                mem_fraction_static=mem_fraction_static,
                kv_pool_gb=kv_pool_gb,
                activation_reserve_gb=activation_reserve_gb,
            )
            self.pool = KVMemoryPool.from_budget(
                num_layers=config.num_hidden_layers,
                num_kv_heads=config.num_key_value_heads,
                head_dim=config.head_dim,
                page_size=page_size,
                dtype=dtype,
                device=device,
                bytes_budget=kv_pool_bytes,
            )
            if not disable_radix_cache:
                self.radix_cache = RadixCache(self.pool)
                self.pool.cache = self.radix_cache
            self._kv_pool_caches = self.pool.kv_caches
            # Pre-grow RoPE so the paged forward stays alloc-free
            # (graph-capture and torch.compile safe).
            self.model.model.rotary_emb.preallocate(
                max_position, device=device, dtype=dtype
            )

            if attention_backend == "flashinfer":
                import flashinfer

                self._fi_workspace = torch.empty(
                    flashinfer_workspace_mb * 1024 * 1024,
                    dtype=torch.uint8,
                    device=device,
                )
                # Two wrappers: one for packed prefill (q_len > 1 per req),
                # one for q_len == 1 decode.  Both reuse the same workspace.
                self._fi_prefill_wrapper = (
                    flashinfer.BatchPrefillWithPagedKVCacheWrapper(
                        self._fi_workspace, kv_layout="NHD"
                    )
                )
                self._fi_decode_wrapper = (
                    flashinfer.BatchDecodeWithPagedKVCacheWrapper(
                        self._fi_workspace, kv_layout="NHD"
                    )
                )
                logger.info(
                    "flashinfer backend ready (workspace=%d MB, page_size=%d)",
                    flashinfer_workspace_mb,
                    page_size,
                )

        if torch_compile:
            logger.info("torch.compile per-layer MLP + RMSNorms (dynamic=True)")
            for layer in self.model.model.layers:
                layer.mlp = torch.compile(layer.mlp, dynamic=True)
                layer.input_layernorm = torch.compile(
                    layer.input_layernorm, dynamic=True
                )
                layer.post_attention_layernorm = torch.compile(
                    layer.post_attention_layernorm, dynamic=True
                )
                layer.self_attn.q_norm = torch.compile(
                    layer.self_attn.q_norm, dynamic=True
                )
                layer.self_attn.k_norm = torch.compile(
                    layer.self_attn.k_norm, dynamic=True
                )

        self.graph_runner: CudaGraphRunner | None = None
        if cuda_graph:
            if cuda_graph_batch_sizes is None:
                cuda_graph_batch_sizes = [1, 2, 4, 8, 16, 32]
            cuda_graph_batch_sizes = sorted(cuda_graph_batch_sizes)

            # flashinfer's graph mode needs a wrapper per bucket built with
            # use_cuda_graph=True and pre-allocated index buffers, so plan()
            # writes scheduler state at stable addresses every step.
            if attention_backend == "flashinfer":
                import flashinfer

                def _i32(*shape: int) -> torch.Tensor:
                    return torch.zeros(*shape, dtype=torch.int32, device=device)

                for bs in cuda_graph_batch_sizes:
                    bufs = dict(
                        batch_indices=torch.arange(
                            bs, dtype=torch.int32, device=device
                        ),
                        positions=_i32(bs),
                        kv_indptr=_i32(bs + 1),
                        kv_indices=_i32(bs * cuda_graph_max_pages),
                        kv_last_page_len=_i32(bs),
                    )
                    self._fi_graph_buffers[bs] = bufs
                    self._fi_graph_wrappers[bs] = (
                        flashinfer.BatchDecodeWithPagedKVCacheWrapper(
                            self._fi_workspace,
                            kv_layout="NHD",
                            use_cuda_graph=True,
                            paged_kv_indptr_buffer=bufs["kv_indptr"],
                            paged_kv_indices_buffer=bufs["kv_indices"],
                            paged_kv_last_page_len_buffer=bufs["kv_last_page_len"],
                        )
                    )
                logger.info(
                    "flashinfer CUDA-graph wrappers built (buckets=%s, max_pages=%d)",
                    cuda_graph_batch_sizes,
                    cuda_graph_max_pages,
                )

            self.graph_runner = CudaGraphRunner(
                self,
                batch_sizes=cuda_graph_batch_sizes,
                max_pages_per_seq=cuda_graph_max_pages,
                max_seqlen_k=max_position,
            )
            self.graph_runner.capture_all()

        logger.info(
            "Engine ready  —  mode=%s, backend=%s, compile=%s, graph=%s, "
            "vocab=%d, stop_ids=%s, params=%dM",
            mode,
            attention_backend if mode == "paged" else "n/a",
            torch_compile,
            bool(cuda_graph),
            len(self.tokenizer),
            self.stop_token_ids,
            sum(p.numel() for p in self.model.parameters()) // 1_000_000,
        )

    # ── KV-pool sizing ──────────────────────────────────────────────────

    def _wrap_model_counter(self, model: CausalLM, is_target: bool) -> CausalLM:
        """Wrap ``model.forward`` to collect forward-pass counters."""
        orig_forward = model.forward

        def counted_forward(*args, **kwargs):
            if is_target:
                if self._count_target_forward:
                    self.target_forward_count_total += 1
            else:
                self._draft_forward_count += 1
            return orig_forward(*args, **kwargs)

        model.forward = counted_forward  # type: ignore[method-assign]
        return model

    def _compute_kv_pool_bytes(
        self,
        mem_fraction_static: float | None,
        kv_pool_gb: float | None,
        activation_reserve_gb: float,
    ) -> int:
        """Resolve the KV-pool byte budget from the various CLI knobs.

        Precedence:
          1. ``kv_pool_gb`` (explicit override) wins.
          2. ``mem_fraction_static`` (the milestone-spec flag): the pool
             gets (total * fraction) - already-allocated weights.
          3. Fall back to ``free GPU memory - activation_reserve_gb``.
        """
        if kv_pool_gb is not None:
            return int(kv_pool_gb * 1e9)

        if not torch.cuda.is_available():
            raise RuntimeError("paged mode requires a CUDA device")
        free, total = torch.cuda.mem_get_info()
        # weights are already allocated by this point, so total - free is a
        # close proxy for "everything else we've claimed so far".
        used = total - free

        if mem_fraction_static is not None:
            static_budget = int(total * mem_fraction_static)
            kv_pool_bytes = max(0, static_budget - used)
            logger.info(
                "mem-fraction-static=%.2f → static budget=%.1f GB, "
                "weights/etc used=%.1f GB → KV pool=%.1f GB",
                mem_fraction_static,
                static_budget / 1e9,
                used / 1e9,
                kv_pool_bytes / 1e9,
            )
            return kv_pool_bytes

        kv_pool_bytes = max(int(1e9), int(free - activation_reserve_gb * 1e9))
        logger.info(
            "GPU free=%.1f GB, activation reserve=%.1f GB → KV pool=%.1f GB",
            free / 1e9,
            activation_reserve_gb,
            kv_pool_bytes / 1e9,
        )
        return kv_pool_bytes

    # ── Tokenization ────────────────────────────────────────────────────

    def tokenize_messages(self, messages: list[dict[str, str]]) -> list[int]:
        """Apply the model's chat template and tokenize into ids."""
        kwargs: dict[str, Any] = dict(
            tokenize=False,
            add_generation_prompt=True,
        )
        # Qwen3 models support enable_thinking; silently ignore if unsupported
        try:
            text = self.tokenizer.apply_chat_template(
                messages, enable_thinking=False, **kwargs
            )
        except TypeError:
            text = self.tokenizer.apply_chat_template(messages, **kwargs)
        return self.tokenizer.encode(text, add_special_tokens=False)

    def decode_token(self, token_id: int) -> str:
        """Decode a single token id back to a string."""
        return self.tokenizer.decode([token_id], skip_special_tokens=True)

    # ── Forward passes (baseline / batched) ─────────────────────────────

    @torch.inference_mode()
    def prefill(self, request: Request) -> int:
        """
        Run the prefill phase for one request.

        Processes the full prompt in a single forward pass, stores the
        resulting KV cache on the request, and samples the first output
        token.

        Returns:
            The first generated token id.
        """
        input_ids = torch.tensor(
            [request.input_ids], dtype=torch.long, device=self.device
        )
        seq_len = input_ids.shape[1]
        position_ids = torch.arange(seq_len, device=self.device).unsqueeze(0)

        self._count_target_forward = True
        logits, kv_caches = self.model(input_ids, position_ids, kv_caches=None)
        request.target_forward_count += 1
        request.kv_cache = kv_caches

        if self.speculative_enabled:
            self._init_spec_state(request)

        # Sample from the last position
        return sample_token(
            logits[:, -1, :], request.sampling_params, request.output_ids
        )

    def decode_step(self, request: Request) -> int:
        """
        Run one decode step for a request that has already been prefilled.

        Feeds the last generated token through the model together with the
        cached KV values, updates the cache, and samples the next token.

        Returns:
            The next generated token id.
        """
        input_ids = torch.tensor(
            [[request.output_ids[-1]]], dtype=torch.long, device=self.device
        )
        # Position = current KV cache length (= num tokens already processed)
        cache_len = request.kv_cache[0][0].shape[2]  # layer 0, key tensor, seq dim
        position_ids = torch.tensor([[cache_len]], device=self.device)

        self._count_target_forward = True
        logits, kv_caches = self.model(
            input_ids, position_ids, kv_caches=request.kv_cache
        )
        request.target_forward_count += 1
        request.kv_cache = kv_caches

        return sample_token(
            logits[:, -1, :], request.sampling_params, request.output_ids
        )

    def is_stop_token(self, token_id: int) -> bool:
        return token_id in self.stop_token_ids

    # ── Batched decode ──────────────────────────────────────────────────

    @torch.inference_mode()
    def batched_decode(self, requests: list[Request]) -> list[int]:
        """
        Decode one token for each request in a single forward pass.

        Pads per-request KV caches to the longest in the batch, builds a
        float attention mask that ignores padding, runs the model once,
        then extracts each request's actual KV (real prefix + new token)
        and samples its next token.
        """
        if not requests:
            return []

        batch_size = len(requests)
        num_layers = len(requests[0].kv_cache)

        # Stack last generated token from each request → (batch, 1)
        input_ids = torch.tensor(
            [[req.output_ids[-1]] for req in requests],
            dtype=torch.long,
            device=self.device,
        )

        # Each request's current KV length and the per-request RoPE position
        cache_lens = [req.kv_cache[0][0].shape[2] for req in requests]
        max_cache_len = max(cache_lens)
        position_ids = torch.tensor(
            [[cl] for cl in cache_lens],
            dtype=torch.long,
            device=self.device,
        )

        # Pad and stack KV caches per layer to (batch, kv_heads, max_cache_len, head_dim)
        padded_kv_caches: list[tuple[torch.Tensor, torch.Tensor]] = []
        for layer_idx in range(num_layers):
            k_list, v_list = [], []
            for req in requests:
                k, v = req.kv_cache[layer_idx]
                pad_len = max_cache_len - k.shape[2]
                if pad_len > 0:
                    k = F.pad(k, (0, 0, 0, pad_len))
                    v = F.pad(v, (0, 0, 0, pad_len))
                k_list.append(k)
                v_list.append(v)
            padded_kv_caches.append(
                (torch.cat(k_list, dim=0), torch.cat(v_list, dim=0))
            )

        # Mask shape (batch, 1, 1, max_cache_len + 1): the attention forward
        # appends the new token to the cache, so kv_len = max_cache_len + 1.
        # Mask only the padding window [cl, max_cache_len) per request.
        attention_mask = torch.zeros(
            batch_size,
            1,
            1,
            max_cache_len + 1,
            device=self.device,
            dtype=self.dtype,
        )
        for i, cl in enumerate(cache_lens):
            attention_mask[i, 0, 0, cl:max_cache_len] = float("-inf")

        self._count_target_forward = True
        logits, new_kv_caches = self.model(
            input_ids,
            position_ids,
            kv_caches=padded_kv_caches,
            attention_mask=attention_mask,
        )
        for req in requests:
            req.target_forward_count += 1

        # Extract each request's real KV (actual prefix + new token at -1).
        token_ids: list[int] = []
        for i, req in enumerate(requests):
            cl = cache_lens[i]
            per_req_kv = []
            for layer_idx in range(num_layers):
                k_full = new_kv_caches[layer_idx][0][i : i + 1]
                v_full = new_kv_caches[layer_idx][1][i : i + 1]
                k_new = torch.cat([k_full[:, :, :cl, :], k_full[:, :, -1:, :]], dim=2)
                v_new = torch.cat([v_full[:, :, :cl, :], v_full[:, :, -1:, :]], dim=2)
                per_req_kv.append((k_new, v_new))
            req.kv_cache = per_req_kv
            token_ids.append(
                sample_token(
                    logits[i : i + 1, -1, :], req.sampling_params, req.output_ids
                )
            )
        return token_ids

    # ── Paged-mode bookkeeping ──────────────────────────────────────────

    def _state(self, req: Request) -> _PagedState:
        """Get-or-create per-request paged state, kept in the engine."""
        s = self._paged_state.get(req.request_id)
        if s is None:
            s = _PagedState()
            self._paged_state[req.request_id] = s
        return s

    def free_paged_state(self, req: Request) -> None:
        """Release a request's pages back to the pool."""
        s = self._paged_state.pop(req.request_id, None)
        if s is None or self.pool is None:
            self._spec_states.pop(req.request_id, None)
            return

        # If cache disabled, return everything directly.
        if self.radix_cache is None:
            if s.page_table:
                self.pool.free(s.page_table)
            self._spec_states.pop(req.request_id, None)
            return

        # Insert only tokens that are actually represented in KV.  Prefill
        # samples the first output token without writing it into KV; each
        # decode step writes the previous output token and samples the next.
        generated_in_kv = max(0, s.cache_seq_len - len(req.input_ids))
        kv_tokens = req.input_ids + req.output_ids[:generated_in_kv]
        aligned_tokens = (
            min(len(kv_tokens), s.cache_seq_len) // self.page_size
        ) * self.page_size
        aligned_pages = aligned_tokens // self.page_size

        if aligned_pages > 0:
            leaf, redundant_pages = self.radix_cache.insert_and_return(
                kv_tokens[:aligned_tokens], s.page_table[:aligned_pages]
            )
            _ = leaf  # leaf may be useful for future instrumentation.
            if redundant_pages:
                to_free = [p for p in redundant_pages if p not in s.borrowed_pages]
                if to_free:
                    self.pool.free(to_free)

        # Any tail pages not represented in page-aligned cache insertion must
        # return to the pool (e.g., the final partial page).
        tail_pages = [p for p in s.page_table[aligned_pages:] if p not in s.borrowed_pages]
        if tail_pages:
            self.pool.free(tail_pages)

        # Release pin on the matched cache prefix (if any).
        self.radix_cache.dec_lock_ref(s.cache_lock_node)
        self._spec_states.pop(req.request_id, None)

    def free_request_state(self, req: Request) -> None:
        """Free per-request non-paged auxiliary state."""
        self._spec_states.pop(req.request_id, None)

    def cancel_prepared_prefill(self, req: Request) -> None:
        """Undo ``prepare_prefill`` for a request that was not admitted."""
        s = self._paged_state.pop(req.request_id, None)
        if s is None or self.radix_cache is None:
            return
        self.radix_cache.dec_lock_ref(s.cache_lock_node)
        self._spec_states.pop(req.request_id, None)

    def prefill_page_growth(self, req: Request, end_pos: int) -> int:
        """Pages still needed to prefill up to ``end_pos`` for ``req``."""
        if self.pool is None:
            return 0
        s = self._state(req)
        need_pages = self.pool.pages_needed(end_pos)
        return max(0, need_pages - len(s.page_table))

    def prepare_prefill(self, req: Request) -> None:
        """Initialize request state for paged prefill, including cache match."""
        if self.pool is None:
            return
        s = self._state(req)
        req.cache_hit_tokens = 0
        req.prefill_pos = 0
        s.page_table = []
        s.cache_seq_len = 0
        s.borrowed_pages = set()
        s.cache_lock_node = None

        if self.radix_cache is None:
            return

        match = self.radix_cache.match_prefix(req.input_ids)
        matched_tokens = match.matched_tokens
        # Ensure at least one token remains to produce first-token logits.
        if matched_tokens >= len(req.input_ids):
            matched_tokens = (
                max(0, len(req.input_ids) - 1) // self.page_size
            ) * self.page_size
        matched_pages = match.matched_pages[: matched_tokens // self.page_size]

        if matched_tokens == 0:
            matched_pages = []

        s.page_table = list(matched_pages)
        s.cache_seq_len = matched_tokens
        s.borrowed_pages = set(matched_pages)
        s.cache_lock_node = match.last_node if matched_tokens > 0 else None
        req.cache_hit_tokens = matched_tokens
        req.prefill_pos = matched_tokens
        self.radix_cache.inc_lock_ref(s.cache_lock_node)

    def _init_spec_state(self, request: Request) -> None:
        """Initialize draft-model KV from the full prompt for a request."""
        if not self.speculative_enabled or self.draft_model is None:
            return
        input_ids = torch.tensor([request.input_ids], dtype=torch.long, device=self.device)
        position_ids = torch.arange(input_ids.shape[1], device=self.device).unsqueeze(0)
        _, kv_caches = self.draft_model(input_ids, position_ids, kv_caches=None)
        self._spec_states[request.request_id] = _SpeculativeState(
            kv_cache=kv_caches, cache_len=input_ids.shape[1]
        )

    def prepare_speculative_decode(self, request: Request) -> None:
        """Ensure draft state exists before first speculative decode."""
        if not self.speculative_enabled:
            return
        state = self._spec_states.get(request.request_id)
        if state is None or state.kv_cache is None:
            self._init_spec_state(request)

    def _spec_state(self, request: Request) -> _SpeculativeState:
        s = self._spec_states.get(request.request_id)
        if s is None:
            s = _SpeculativeState()
            self._spec_states[request.request_id] = s
        return s

    def _draft_next_token(
        self,
        request: Request,
        state: _SpeculativeState,
        token_id: int,
    ) -> tuple[int, _SpeculativeState]:
        assert self.draft_model is not None
        input_ids = torch.tensor([[token_id]], dtype=torch.long, device=self.device)
        position_ids = torch.tensor([[state.cache_len]], dtype=torch.long, device=self.device)
        logits, kv_cache = self.draft_model(input_ids, position_ids, kv_caches=state.kv_cache)
        next_token = sample_token_tensor(logits[:, -1, :], request.sampling_params, request.output_ids)
        return int(next_token.item()), _SpeculativeState(kv_cache=kv_cache, cache_len=state.cache_len + 1)

    def _sample_tokens_from_logits(
        self,
        request: Request,
        logits: torch.Tensor,
        candidate_tokens: list[int],
        base_output_ids: list[int],
    ) -> tuple[list[int], int]:
        if request.sampling_params.temperature == 0:
            return self._sample_tokens_from_logits_greedy(
                request, logits, candidate_tokens, base_output_ids
            )
        return self._sample_tokens_from_logits_stochastic(
            request, logits, candidate_tokens, base_output_ids
        )

    def _sample_tokens_from_logits_greedy(
        self,
        request: Request,
        logits: torch.Tensor,
        candidate_tokens: list[int],
        base_output_ids: list[int],
    ) -> tuple[list[int], int | None]:
        accepted: list[int] = []
        for i, draft_tok in enumerate(candidate_tokens):
            sampled = sample_token(
                logits[i : i + 1],
                request.sampling_params,
                base_output_ids + accepted,
            )
            if sampled != draft_tok:
                return accepted, sampled
            accepted.append(draft_tok)
            if self.is_stop_token(draft_tok) or len(base_output_ids) + len(accepted) >= request.sampling_params.max_new_tokens:
                return accepted, None
        if len(base_output_ids) + len(accepted) >= request.sampling_params.max_new_tokens:
            return accepted, None
        fallback = sample_token(
            logits[len(candidate_tokens) : len(candidate_tokens) + 1],
            request.sampling_params,
            base_output_ids + accepted,
        )
        return accepted, fallback

    def _sample_tokens_from_logits_stochastic(
        self,
        request: Request,
        logits: torch.Tensor,
        candidate_tokens: list[int],
        base_output_ids: list[int],
    ) -> tuple[list[int], int | None]:
        # Deterministically re-use the same random draws that sequential
        # decoding would consume, while still verifying in one target pass.
        accepted: list[int] = []
        rng_state = torch.random.get_rng_state()
        candidate_probs: list[torch.Tensor] = []
        for i in range(len(candidate_tokens) + 1):
            candidate_probs.append(
                sampling_probs(
                    logits[i : i + 1],
                    request.sampling_params,
                    base_output_ids + accepted,
                )
            )
            if i < len(candidate_tokens):
                accepted.append(candidate_tokens[i])
        accepted = []
        torch.random.set_rng_state(rng_state)
        for i, draft_tok in enumerate(candidate_tokens):
            sampled = int(sample_from_probs(candidate_probs[i]).item())
            if sampled != draft_tok:
                return accepted, sampled
            accepted.append(draft_tok)
            if self.is_stop_token(draft_tok) or len(base_output_ids) + len(accepted) >= request.sampling_params.max_new_tokens:
                return accepted, None
        if len(base_output_ids) + len(accepted) >= request.sampling_params.max_new_tokens:
            return accepted, None
        fallback = int(sample_from_probs(candidate_probs[len(candidate_tokens)]).item())
        return accepted, fallback

    @torch.inference_mode()
    def speculative_decode_step(self, request: Request) -> list[int]:
        """Decode multiple tokens for one request via draft+verify."""
        if not self.speculative_enabled or self.draft_model is None:
            return [self.decode_step(request)]
        if request.sampling_params.temperature != 0 and not self._spec_greedy_only_logged:
            logger.warning(
                "Speculative path currently uses direct token matching; "
                "greedy sampling is recommended for guaranteed equivalence."
            )
            self._spec_greedy_only_logged = True

        state = self._spec_state(request)
        if state.kv_cache is None:
            self._init_spec_state(request)
            state = self._spec_state(request)

        if len(request.output_ids) >= request.sampling_params.max_new_tokens:
            return []

        last_token = request.output_ids[-1]
        draft_tokens: list[int] = []
        rollback_states: list[_SpeculativeState] = []
        cur_state = state
        cur_token = last_token
        max_draft = min(
            self.speculative_num_draft_tokens,
            max(0, request.sampling_params.max_new_tokens - len(request.output_ids)),
        )

        if self.mode == "paged" and self.pool is not None:
            s = self._state(request)
            start = s.cache_seq_len
            available = self.pool.num_free + self.pool.num_evictable
            if self.pool.pages_needed(start + 1) - len(s.page_table) > available:
                return []
            while max_draft > 0:
                needed = max(0, self.pool.pages_needed(start + 1 + max_draft) - len(s.page_table))
                if needed <= available:
                    break
                max_draft -= 1

        if self.mode != "paged" and max_draft <= 0:
            tok = self.decode_step(request)
            _, advanced_state = self._draft_next_token(request, state, last_token)
            self._spec_states[request.request_id] = advanced_state
            return [tok]

        for _ in range(max_draft):
            next_tok, nxt_state = self._draft_next_token(request, cur_state, cur_token)
            draft_tokens.append(next_tok)
            rollback_states.append(nxt_state)
            cur_state = nxt_state
            cur_token = next_tok

        token_seq = [last_token] + draft_tokens
        if self.mode == "paged":
            verify_logits = self._spec_verify_paged(request, token_seq)
            kv_caches = None
        else:
            cache_len = request.kv_cache[0][0].shape[2]
            input_ids = torch.tensor([token_seq], dtype=torch.long, device=self.device)
            position_ids = torch.arange(
                cache_len,
                cache_len + len(token_seq),
                dtype=torch.long,
                device=self.device,
            ).unsqueeze(0)

            self._count_target_forward = True
            logits, kv_caches = self.model(input_ids, position_ids, kv_caches=request.kv_cache)
            request.target_forward_count += 1
            verify_logits = logits[0]
        request.speculative_verify_steps += 1
        accepted, mismatch_or_extra = self._sample_tokens_from_logits(
            request,
            verify_logits,
            draft_tokens,
            request.output_ids,
        )
        if mismatch_or_extra is not None:
            emitted = accepted + [mismatch_or_extra]
        else:
            emitted = accepted
        request.speculative_emitted_tokens += len(emitted)
        request.speculative_accepted_draft_tokens += len(accepted)
        if self.mode == "paged":
            s = self._state(request)
            s.cache_seq_len += len(emitted)
            committed_pages = self.pool.pages_needed(s.cache_seq_len)
            if len(s.page_table) > committed_pages:
                unused_pages = s.page_table[committed_pages:]
                s.page_table = s.page_table[:committed_pages]
                self.pool.free(unused_pages)

        if self.mode != "paged":
            assert kv_caches is not None
            old_len = request.kv_cache[0][0].shape[2]
            new_len = old_len + len(emitted)
            trimmed: list[tuple[torch.Tensor, torch.Tensor]] = []
            for k, v in kv_caches:
                trimmed.append((k[:, :, :new_len, :], v[:, :, :new_len, :]))
            request.kv_cache = trimmed

        accepted_count = len(accepted)
        consumed_this_step = len(emitted)  # target cache advances by emitted count.
        if consumed_this_step <= len(rollback_states):
            # rollback_states[i] = draft KV after consuming i+1 inputs from token_seq
            # where token_seq = [last_token] + draft_tokens.
            if consumed_this_step > 0:
                self._spec_states[request.request_id] = rollback_states[consumed_this_step - 1]
            else:
                self._spec_states[request.request_id] = state
        elif consumed_this_step == len(rollback_states) + 1 and draft_tokens:
            # Full-accept case consumes one more token (draft_tokens[-1]) than the
            # drafted rollout states include; advance draft KV by one no-op step.
            _, advanced_state = self._draft_next_token(
                request, rollback_states[-1], draft_tokens[-1]
            )
            self._spec_states[request.request_id] = advanced_state
        elif len(rollback_states) == 0 and consumed_this_step == 1:
            _, advanced_state = self._draft_next_token(
                request, state, last_token
            )
            self._spec_states[request.request_id] = advanced_state
        else:
            # Defensive fallback: keep prior state if lengths are unexpected.
            self._spec_states[request.request_id] = state
        return emitted

    def _spec_verify_paged(self, request: Request, token_seq: list[int]) -> torch.Tensor:
        """Run one paged verify forward for a single request."""
        assert self.pool is not None
        s = self._state(request)
        start = s.cache_seq_len
        end = start + len(token_seq)
        need_pages = self.pool.pages_needed(end)
        if need_pages > len(s.page_table):
            s.page_table.extend(self.pool.allocate(need_pages - len(s.page_table)))

        input_ids = _to_long(token_seq, self.device).unsqueeze(0)
        position_ids = _to_long(list(range(start, end)), self.device).unsqueeze(0)
        last_idx = _to_long(list(range(len(token_seq))), self.device)
        common = dict(
            kv_pool_caches=self._kv_pool_caches,
            logits_indices=last_idx,
        )
        if self.attention_backend == "flashinfer":
            backend_kwargs = self._fi_kwargs_prefill(
                [s],
                [len(token_seq)],
                q_start_pos=[start],
                kv_seq_lens=[end],
            )
        else:
            cu = _cu_seqlens([len(token_seq)], self.device)
            backend_kwargs = self._fa_kwargs_prefill(
                [s],
                [len(token_seq)],
                cu,
                q_start_pos=[start],
                k_seq_lens=[end],
            )
        self._count_target_forward = True
        logits, _ = self.model(input_ids, position_ids, **common, **backend_kwargs)
        request.target_forward_count += 1
        # Only advance logical sequence by accepted+replacement (done by caller).
        return logits[0]

    # ── Paged prefill (varlen, packed, no padding) ──────────────────────

    @torch.inference_mode()
    def paged_batched_prefill(self, requests: list[Request]) -> list[int]:
        """Pack N prompts into one varlen forward; sample first token each."""
        if not requests:
            return []
        assert self.pool is not None
        states = [self._state(r) for r in requests]

        seq_lens: list[int] = []
        seq_starts: list[int] = []
        for r, s in zip(requests, states):
            start = s.cache_seq_len
            need_pages = self.pool.pages_needed(len(r.input_ids))
            if need_pages > len(s.page_table):
                s.page_table.extend(self.pool.allocate(need_pages - len(s.page_table)))
            seq_starts.append(start)
            seq_lens.append(len(r.input_ids) - start)

        if any(n <= 0 for n in seq_lens):
            raise RuntimeError("paged_batched_prefill expects at least one uncached token")

        cu = _cu_seqlens(seq_lens, self.device)

        flat_ids = [
            t
            for r, start in zip(requests, seq_starts)
            for t in r.input_ids[start:]
        ]
        flat_pos = [
            p
            for start, n in zip(seq_starts, seq_lens)
            for p in range(start, start + n)
        ]
        input_ids = _to_long(flat_ids, self.device).unsqueeze(0)  # (1, T) packed
        position_ids = _to_long(flat_pos, self.device).unsqueeze(0)
        last_idx = (cu[1:] - 1).long()

        common = dict(
            kv_pool_caches=self._kv_pool_caches,
            logits_indices=last_idx,
        )
        if self.attention_backend == "flashinfer":
            backend_kwargs = self._fi_kwargs_prefill(
                states,
                seq_lens,
                q_start_pos=seq_starts,
                kv_seq_lens=[len(r.input_ids) for r in requests],
            )
        else:
            backend_kwargs = self._fa_kwargs_prefill(
                states,
                seq_lens,
                cu,
                q_start_pos=seq_starts,
                k_seq_lens=[len(r.input_ids) for r in requests],
            )

        self._count_target_forward = True
        logits, _ = self.model(input_ids, position_ids, **common, **backend_kwargs)
        for req in requests:
            req.target_forward_count += 1
        # (1, num_seqs, vocab) thanks to logits_indices

        out: list[int] = []
        for i, (r, s, start, n) in enumerate(
            zip(requests, states, seq_starts, seq_lens)
        ):
            s.cache_seq_len = start + n
            out.append(
                sample_token(logits[0, i : i + 1], r.sampling_params, r.output_ids)
            )
        return out
    
    @torch.inference_mode()
    def chunked_prefill(
        self, requests: list[Request], token_budget: int
    ) -> list[tuple[Request, int]]:
        """Append one prompt chunk per request; return requests that finish prefill.

        The scheduler controls which requests are passed in each step. This
        method only advances prefill state for those requests and samples first
        tokens for the subset whose prompt became fully prefetched this call.
        """
        if not requests:
            return []
        assert self.pool is not None

        active_reqs: list[Request] = []
        active_states: list[_PagedState] = []
        chunk_lens: list[int] = []
        chunk_starts: list[int] = []
        new_k_lens: list[int] = []
        flat_ids: list[int] = []
        flat_pos: list[int] = []

        budget_left = token_budget
        for r in requests:
            if budget_left <= 0:
                break
            if r.prefill_pos >= len(r.input_ids):
                continue
            start = r.prefill_pos
            end = min(start + self.chunk_size, len(r.input_ids), start + budget_left)
            n = end - start
            if n <= 0:
                continue

            s = self._state(r)
            need_pages = self.pool.pages_needed(end)
            if need_pages > len(s.page_table):
                extra_pages = need_pages - len(s.page_table)
                if extra_pages > self.pool.num_free + self.pool.num_evictable:
                    continue
                s.page_table.extend(self.pool.allocate(extra_pages))

            active_reqs.append(r)
            active_states.append(s)
            chunk_lens.append(n)
            chunk_starts.append(start)
            new_k_lens.append(end)
            flat_ids.extend(r.input_ids[start:end])
            flat_pos.extend(range(start, end))
            budget_left -= n

        if not active_reqs:
            return []

        cu = _cu_seqlens(chunk_lens, self.device)
        input_ids = _to_long(flat_ids, self.device).unsqueeze(0)
        position_ids = _to_long(flat_pos, self.device).unsqueeze(0)
        last_idx = (cu[1:] - 1).long()

        common = dict(
            kv_pool_caches=self._kv_pool_caches,
            logits_indices=last_idx,
        )
        if self.attention_backend == "flashinfer":
            backend_kwargs = self._fi_kwargs_prefill(
                active_states,
                chunk_lens,
                q_start_pos=chunk_starts,
                kv_seq_lens=new_k_lens,
            )
        else:
            backend_kwargs = self._fa_kwargs_prefill(
                active_states,
                chunk_lens,
                cu,
                q_start_pos=chunk_starts,
                k_seq_lens=new_k_lens,
            )

        self._count_target_forward = True
        logits, _ = self.model(input_ids, position_ids, **common, **backend_kwargs)
        for req in active_reqs:
            req.target_forward_count += 1

        completed: list[tuple[Request, int]] = []
        for i, (r, s, n) in enumerate(zip(active_reqs, active_states, chunk_lens)):
            r.prefill_pos += n
            s.cache_seq_len = r.prefill_pos
            if r.prefill_pos == len(r.input_ids):
                token_id = sample_token(
                    logits[0, i : i + 1], r.sampling_params, r.output_ids
                )
                completed.append((r, token_id))
        return completed

    # ── Backend-specific prefill metadata builders ─────────────────────

    def _fa_kwargs_prefill(
        self,
        states: list[_PagedState],
        seq_lens: list[int],
        cu: torch.Tensor,
        q_start_pos: list[int] | None = None,
        k_seq_lens: list[int] | None = None,
    ) -> dict:
        """flash_attn varlen prefill metadata: slot_mapping + block_table."""
        ps = self.page_size
        if q_start_pos is None:
            q_start_pos = [0] * len(seq_lens)
        if k_seq_lens is None:
            k_seq_lens = seq_lens

        slot_mapping = _to_long(
            [
                s.page_table[pos // ps] * ps + pos % ps
                for s, n, start in zip(states, seq_lens, q_start_pos)
                for pos in range(start, start + n)
            ],
            self.device,
        )
        cu_k = _cu_seqlens(k_seq_lens, self.device)
        # max_seqlen_* pinned to max_position (a constant) so torch.compile
        # doesn't retrace as actual lengths grow.  The kernel uses
        # cu_seqlens_* for true lengths; max_seqlen_* only sizes the grid.
        return dict(
            slot_mapping=slot_mapping,
            cu_seqlens_q=cu,
            cu_seqlens_k=cu_k,
            max_seqlen_q=self.max_position,
            max_seqlen_k=self.max_position,
            block_table=_page_table([s.page_table for s in states], self.device),
        )

    def _fi_kwargs_prefill(
        self,
        states: list[_PagedState],
        seq_lens: list[int],
        q_start_pos: list[int] | None = None,
        kv_seq_lens: list[int] | None = None,
    ) -> dict:
        """flashinfer prefill metadata: plan() the wrapper and bundle the
        per-token append metadata."""
        assert self._fi_prefill_wrapper is not None
        assert self.pool is not None
        ps = self.page_size
        if q_start_pos is None:
            q_start_pos = [0] * len(seq_lens)
        if kv_seq_lens is None:
            kv_seq_lens = seq_lens

        # batch_indices[i], positions[i] tell append_paged_kv_cache where
        # the i-th token in the packed flat tensor lives in the pool.
        batch_indices = torch.tensor(
            [b for b, n in enumerate(seq_lens) for _ in range(n)],
            dtype=torch.int32,
            device=self.device,
        )
        positions = torch.tensor(
            [
                p
                for start, n in zip(q_start_pos, seq_lens)
                for p in range(start, start + n)
            ],
            dtype=torch.int32,
            device=self.device,
        )

        # Per-request KV layout:
        #   kv_indptr  — prefix sum of pages-per-request  (B+1,)
        #   kv_indices — flat list of page indices         (sum_pages,)
        #   kv_last_page_len — fill of the last page       (B,)
        page_counts = [self.pool.pages_needed(n) for n in kv_seq_lens]
        kv_indptr = _to_int32_cumsum(page_counts, self.device)
        kv_indices = torch.tensor(
            [
                p
                for s, pc in zip(states, page_counts)
                for p in s.page_table[:pc]
            ],
            dtype=torch.int32,
            device=self.device,
        )
        kv_last_page_len = torch.tensor(
            [((n - 1) % ps) + 1 if n > 0 else 0 for n in kv_seq_lens],
            dtype=torch.int32,
            device=self.device,
        )
        qo_indptr = _to_int32_cumsum(seq_lens, self.device)

        self._fi_prefill_wrapper.plan(
            qo_indptr=qo_indptr,
            paged_kv_indptr=kv_indptr,
            paged_kv_indices=kv_indices,
            paged_kv_last_page_len=kv_last_page_len,
            num_qo_heads=self._num_qo_heads,
            num_kv_heads=self._num_kv_heads,
            head_dim_qk=self._head_dim,
            page_size=ps,
            causal=True,
            q_data_type=self.dtype,
        )

        return dict(
            fi_ctx=FlashInferContext(
                wrapper=self._fi_prefill_wrapper,
                batch_indices=batch_indices,
                positions=positions,
                kv_indptr=kv_indptr,
                kv_indices=kv_indices,
                kv_last_page_len=kv_last_page_len,
            )
        )

    # ── Paged decode (varlen, q_len=1 per req) ──────────────────────────

    @torch.inference_mode()
    def paged_batched_decode(self, requests: list[Request]) -> list[int]:
        """One new token per request — tries CUDA graph; falls back to eager."""
        if not requests:
            return []
        assert self.pool is not None
        states = [self._state(r) for r in requests]

        # Grow page tables if cache_seq_len + 1 outgrows the current allocation.
        for s in states:
            need = self.pool.pages_needed(s.cache_seq_len + 1)
            if need > len(s.page_table):
                s.page_table.extend(self.pool.allocate(need - len(s.page_table)))

        max_pages = max(len(s.page_table) for s in states)
        if self.graph_runner is not None and self.graph_runner.can_handle(
            len(requests), max_pages
        ):
            logits = self.graph_runner.run(requests, states)
        else:
            logits = self._paged_decode_eager(requests, states)
        for req in requests:
            req.target_forward_count += 1

        out: list[int] = []
        for i, (r, s) in enumerate(zip(requests, states)):
            s.cache_seq_len += 1
            out.append(
                sample_token(logits[i : i + 1], r.sampling_params, r.output_ids)
            )
        return out

    def _paged_decode_eager(
        self, requests: list[Request], states: list[_PagedState]
    ) -> torch.Tensor:
        input_ids = _to_long(
            [r.output_ids[-1] for r in requests], self.device
        ).unsqueeze(0)
        position_ids = _to_long(
            [s.cache_seq_len for s in states], self.device
        ).unsqueeze(0)

        if self.attention_backend == "flashinfer":
            backend_kwargs = self._fi_kwargs_decode(states)
        else:
            backend_kwargs = self._fa_kwargs_decode(states, len(requests))

        self._count_target_forward = True
        logits, _ = self.model(
            input_ids,
            position_ids,
            kv_pool_caches=self._kv_pool_caches,
            **backend_kwargs,
        )
        return logits[0]  # strip the packed batch dim → (B, vocab)

    # ── Backend-specific decode metadata builders ──────────────────────

    def _fa_kwargs_decode(
        self, states: list[_PagedState], batch_size: int
    ) -> dict:
        """flash_attn varlen decode metadata (q_len == 1 per request)."""
        ps = self.page_size
        cu_q = _cu_seqlens([1] * batch_size, self.device)
        cu_k = _cu_seqlens([s.cache_seq_len + 1 for s in states], self.device)
        slot_mapping = _to_long(
            [
                s.page_table[s.cache_seq_len // ps] * ps + s.cache_seq_len % ps
                for s in states
            ],
            self.device,
        )
        return dict(
            slot_mapping=slot_mapping,
            cu_seqlens_q=cu_q,
            cu_seqlens_k=cu_k,
            max_seqlen_q=1,
            # max_seqlen_k pinned to max_position so torch.compile doesn't
            # recompile as cache_seq_len grows.  See note in prefill.
            max_seqlen_k=self.max_position,
            block_table=_page_table([s.page_table for s in states], self.device),
        )

    def _fi_kwargs_decode(self, states: list[_PagedState]) -> dict:
        """flashinfer decode metadata: plan() the decode wrapper."""
        assert self._fi_decode_wrapper is not None
        ps = self.page_size

        # The "+1" reflects the freshly-appended decode token: that token
        # is being scattered into the pool now, so it counts toward the
        # KV that attention reads.
        new_lens = [s.cache_seq_len + 1 for s in states]
        page_counts = [self.pool.pages_needed(n) for n in new_lens]  # type: ignore[union-attr]
        assert all(
            pc <= len(s.page_table) for pc, s in zip(page_counts, states)
        ), "decode pages must already be allocated by paged_batched_decode"

        kv_indptr = _to_int32_cumsum(page_counts, self.device)
        kv_indices = torch.tensor(
            [
                p
                for s, pc in zip(states, page_counts)
                for p in s.page_table[:pc]
            ],
            dtype=torch.int32,
            device=self.device,
        )
        kv_last_page_len = torch.tensor(
            [((n - 1) % ps) + 1 for n in new_lens],
            dtype=torch.int32,
            device=self.device,
        )

        # The new K/V slot for each request: token index = cache_seq_len.
        batch_indices = torch.arange(
            len(states), dtype=torch.int32, device=self.device
        )
        positions = torch.tensor(
            [s.cache_seq_len for s in states],
            dtype=torch.int32,
            device=self.device,
        )

        self._fi_decode_wrapper.plan(
            indptr=kv_indptr,
            indices=kv_indices,
            last_page_len=kv_last_page_len,
            num_qo_heads=self._num_qo_heads,
            num_kv_heads=self._num_kv_heads,
            head_dim=self._head_dim,
            page_size=ps,
            q_data_type=self.dtype,
        )
        return dict(
            fi_ctx=FlashInferContext(
                wrapper=self._fi_decode_wrapper,
                batch_indices=batch_indices,
                positions=positions,
                kv_indptr=kv_indptr,
                kv_indices=kv_indices,
                kv_last_page_len=kv_last_page_len,
            )
        )


# ── helpers (paged) ────────────────────────────────────────────────────


def _to_long(xs: list[int], device: str) -> torch.Tensor:
    return torch.tensor(xs, dtype=torch.long, device=device)


def _cu_seqlens(seq_lens: list[int], device: str) -> torch.Tensor:
    """Cumulative seqlens prefixed with 0 — varlen API format."""
    s = torch.tensor(seq_lens, dtype=torch.int32, device=device)
    return torch.cat(
        [torch.zeros(1, dtype=torch.int32, device=device), s.cumsum(0).int()]
    )


def _to_int32_cumsum(counts: list[int], device: str) -> torch.Tensor:
    """``[0, c0, c0+c1, …]`` as int32 — flashinfer's indptr/qo_indptr format."""
    s = torch.tensor(counts, dtype=torch.int32, device=device)
    return torch.cat(
        [torch.zeros(1, dtype=torch.int32, device=device), s.cumsum(0).int()]
    )


def _page_table(tables: list[list[int]], device: str) -> torch.Tensor:
    """Pack ragged per-request page tables into a (B, max_pages) int32 tensor."""
    max_pages = max(len(b) for b in tables)
    bt = torch.zeros(len(tables), max_pages, dtype=torch.int32, device=device)
    for i, b in enumerate(tables):
        bt[i, : len(b)] = torch.tensor(b, dtype=torch.int32, device=device)
    return bt


# ── CUDA-graph runner (paged decode only, extra credit) ────────────────


class CudaGraphRunner:
    """Capture the paged decode forward at fixed batch sizes; replay at runtime.

    Pre-allocated input tensors hold stable identities; replay rewrites
    their contents.  Padded slots write throwaway K/V into the pool's
    reserved scratch page at distinct offsets so concurrent ``index_copy_``
    writes from the kernel don't race.

    Both paged backends are supported:

      flash_attn  — captures ``flash_attn_varlen_func``; per-step metadata
                    is `slot_mapping`, `cu_seqlens_*`, `block_table`.

      flashinfer  — captures ``wrapper.run`` + ``append_paged_kv_cache``;
                    per-step metadata is `kv_indptr`, `kv_indices`,
                    `kv_last_page_len`, `positions`.  Each bucket owns a
                    wrapper built with ``use_cuda_graph=True`` so its
                    ``plan()`` writes scheduler state into the same
                    pre-allocated buffers every step.
    """

    def __init__(
        self,
        engine: "Engine",
        batch_sizes: list[int],
        max_pages_per_seq: int,
        max_seqlen_k: int,
    ):
        assert engine.pool is not None
        self.engine = engine
        self.pool = engine.pool
        self.batch_sizes = sorted(batch_sizes)
        self.max_pages = max_pages_per_seq
        self.max_seqlen_k = max_seqlen_k
        self.scratch = self.pool.SCRATCH_PAGE
        self.device = self.pool.device
        self.page_size = self.pool.page_size
        self.graphs: dict[int, dict] = {}

    def can_handle(self, B: int, max_pages: int) -> bool:
        return B <= self.batch_sizes[-1] and max_pages <= self.max_pages

    def capture_all(self) -> None:
        self._mempool = torch.cuda.graph_pool_handle()
        for bs in self.batch_sizes:
            self._capture(bs)
        logger.info("Captured CUDA graphs for batch sizes %s", self.batch_sizes)

    def _capture(self, bs: int) -> None:
        if self.engine.attention_backend == "flashinfer":
            self._capture_flashinfer(bs)
        else:
            self._capture_flash_attn(bs)

    def _capture_flash_attn(self, bs: int) -> None:
        d = self.device
        # Pre-allocated input tensors — shapes fixed at capture, contents
        # rewritten at replay.  All point at the scratch page so a stray
        # capture-time K/V write goes nowhere harmful.
        ids = torch.zeros(1, bs, dtype=torch.long, device=d)
        pos = torch.zeros(1, bs, dtype=torch.long, device=d)
        slot = torch.full(
            (bs,), self.scratch * self.page_size, dtype=torch.long, device=d
        )
        cu = torch.arange(bs + 1, dtype=torch.int32, device=d)
        pt = torch.full((bs, self.max_pages), self.scratch, dtype=torch.int32, device=d)

        kwargs = dict(
            kv_pool_caches=self.engine._kv_pool_caches,
            slot_mapping=slot,
            cu_seqlens_q=cu,
            cu_seqlens_k=cu,
            max_seqlen_q=1,
            max_seqlen_k=self.max_seqlen_k,
            block_table=pt,
        )
        for _ in range(3):
            with torch.inference_mode():
                _ = self.engine.model(ids, pos, **kwargs)
        torch.cuda.synchronize()

        graph = torch.cuda.CUDAGraph()
        with torch.cuda.graph(graph, pool=self._mempool):
            with torch.inference_mode():
                logits, _ = self.engine.model(ids, pos, **kwargs)
        self.graphs[bs] = dict(
            graph=graph,
            input_ids=ids,
            position_ids=pos,
            slot_mapping=slot,
            cu=cu,
            page_table=pt,
            logits=logits,
        )

    def _capture_flashinfer(self, bs: int) -> None:
        """flashinfer + CUDA-graph capture.

        plan() runs *outside* the captured region (its setup kernels write
        scheduler state into the workspace at addresses pinned by the
        wrapper's construction-time buffers).  The captured region is the
        model forward, whose ``wrapper.run`` and ``append_paged_kv_cache``
        calls then read from those stable addresses on every replay.
        """
        d = self.device
        e = self.engine
        bufs = e._fi_graph_buffers[bs]
        wrapper = e._fi_graph_wrappers[bs]
        page_size = self.page_size
        max_pages = self.max_pages

        ids = torch.zeros(1, bs, dtype=torch.long, device=d)
        pos = torch.zeros(1, bs, dtype=torch.long, device=d)

        # Worst-case capture-time schedule: every request owns max_pages
        # full scratch pages.  Replay will plan() with possibly-smaller
        # totals; flashinfer's use_cuda_graph mode guarantees the kernel
        # launch shape stays constant at fixed bs.
        bufs["kv_indptr"].copy_(
            torch.arange(
                0, (bs + 1) * max_pages, max_pages, dtype=torch.int32, device=d
            )
        )
        bufs["kv_indices"].fill_(self.scratch)
        bufs["kv_last_page_len"].fill_(page_size)
        # Distinct slots in the scratch page so padded K/V scatters don't
        # race with each other.
        bufs["positions"].copy_(torch.arange(bs, dtype=torch.int32, device=d))

        wrapper.plan(
            indptr=bufs["kv_indptr"],
            indices=bufs["kv_indices"],
            last_page_len=bufs["kv_last_page_len"],
            num_qo_heads=e._num_qo_heads,
            num_kv_heads=e._num_kv_heads,
            head_dim=e._head_dim,
            page_size=page_size,
            q_data_type=e.dtype,
        )

        fi_ctx = FlashInferContext(
            wrapper=wrapper,
            batch_indices=bufs["batch_indices"],
            positions=bufs["positions"],
            kv_indptr=bufs["kv_indptr"],
            kv_indices=bufs["kv_indices"],
            kv_last_page_len=bufs["kv_last_page_len"],
        )
        kwargs = dict(kv_pool_caches=e._kv_pool_caches, fi_ctx=fi_ctx)

        for _ in range(3):
            with torch.inference_mode():
                _ = e.model(ids, pos, **kwargs)
        torch.cuda.synchronize()

        graph = torch.cuda.CUDAGraph()
        with torch.cuda.graph(graph, pool=self._mempool):
            with torch.inference_mode():
                logits, _ = e.model(ids, pos, **kwargs)
        self.graphs[bs] = dict(
            graph=graph,
            input_ids=ids,
            position_ids=pos,
            bufs=bufs,
            wrapper=wrapper,
            logits=logits,
        )

    def run(
        self, requests: list[Request], states: list[_PagedState]
    ) -> torch.Tensor:
        B = len(requests)
        bs = next(b for b in self.batch_sizes if b >= B)
        if self.engine.attention_backend == "flashinfer":
            return self._run_flashinfer(requests, states, B, bs)
        return self._run_flash_attn(requests, states, B, bs)

    def _run_flash_attn(
        self,
        requests: list[Request],
        states: list[_PagedState],
        B: int,
        bs: int,
    ) -> torch.Tensor:
        g = self.graphs[bs]
        d = self.device

        g["input_ids"][0, :B].copy_(
            _to_long([r.output_ids[-1] for r in requests], d)
        )
        g["position_ids"][0, :B].copy_(
            _to_long([s.cache_seq_len for s in states], d)
        )
        g["slot_mapping"][:B].copy_(
            _to_long(
                [
                    s.page_table[s.cache_seq_len // self.page_size] * self.page_size
                    + s.cache_seq_len % self.page_size
                    for s in states
                ],
                d,
            )
        )
        seq_k = torch.tensor(
            [s.cache_seq_len + 1 for s in states], dtype=torch.int32, device=d
        )
        cu_k = torch.cat(
            [torch.zeros(1, dtype=torch.int32, device=d), seq_k.cumsum(0).int()]
        )
        g["cu"][: B + 1].copy_(cu_k)

        g["page_table"][:B].fill_(self.scratch)
        for i, s in enumerate(states):
            g["page_table"][i, : len(s.page_table)] = torch.tensor(
                s.page_table, dtype=torch.int32, device=d
            )

        if bs > B:
            n_pad = bs - B
            g["input_ids"][0, B:].zero_()
            g["position_ids"][0, B:].zero_()
            g["slot_mapping"][B:].copy_(
                self.scratch * self.page_size
                + torch.arange(n_pad, dtype=torch.long, device=d)
            )
            tail = cu_k[-1].item()
            g["cu"][B + 1 : bs + 1].copy_(
                tail + torch.arange(1, n_pad + 1, dtype=torch.int32, device=d)
            )
            g["page_table"][B:].fill_(self.scratch)

        g["graph"].replay()
        return g["logits"][0, :B]

    def _run_flashinfer(
        self,
        requests: list[Request],
        states: list[_PagedState],
        B: int,
        bs: int,
    ) -> torch.Tensor:
        g = self.graphs[bs]
        d = self.device
        e = self.engine
        bufs = g["bufs"]
        wrapper = g["wrapper"]
        page_size = self.page_size

        # Per-real-request page schedule.
        page_counts = [e.pool.pages_needed(s.cache_seq_len + 1) for s in states]
        last_lens = [((s.cache_seq_len) % page_size) + 1 for s in states]
        # Padded slots: one scratch page each (cumulative +1), last_len=1.
        n_pad = bs - B
        cum = [0]
        for pc in page_counts:
            cum.append(cum[-1] + pc)
        for _ in range(n_pad):
            cum.append(cum[-1] + 1)
        n_total = cum[-1]

        indices: list[int] = []
        for s, pc in zip(states, page_counts):
            indices.extend(s.page_table[:pc])
        indices.extend([self.scratch] * n_pad)

        positions = [s.cache_seq_len for s in states]
        positions.extend(range(n_pad))  # distinct scratch-page slots

        last_full = last_lens + [1] * n_pad

        bufs["kv_indptr"].copy_(torch.tensor(cum, dtype=torch.int32, device=d))
        bufs["kv_indices"][:n_total].copy_(
            torch.tensor(indices, dtype=torch.int32, device=d)
        )
        bufs["kv_last_page_len"].copy_(
            torch.tensor(last_full, dtype=torch.int32, device=d)
        )
        bufs["positions"].copy_(torch.tensor(positions, dtype=torch.int32, device=d))

        wrapper.plan(
            indptr=bufs["kv_indptr"],
            indices=bufs["kv_indices"][:n_total],
            last_page_len=bufs["kv_last_page_len"],
            num_qo_heads=e._num_qo_heads,
            num_kv_heads=e._num_kv_heads,
            head_dim=e._head_dim,
            page_size=page_size,
            q_data_type=e.dtype,
        )

        g["input_ids"][0, :B].copy_(
            _to_long([r.output_ids[-1] for r in requests], d)
        )
        g["position_ids"][0, :B].copy_(
            _to_long([s.cache_seq_len for s in states], d)
        )
        if bs > B:
            g["input_ids"][0, B:].zero_()
            g["position_ids"][0, B:].zero_()

        g["graph"].replay()
        return g["logits"][0, :B]
