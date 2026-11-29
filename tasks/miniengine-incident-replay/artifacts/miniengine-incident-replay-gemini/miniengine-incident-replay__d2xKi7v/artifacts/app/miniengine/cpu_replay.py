"""Local construction and trace driving for the MiniEngine serving path."""

from collections import defaultdict
from queue import Empty

import torch

from miniengine.core import Request, RequestStatus, SamplingParams
from miniengine.engine import Engine
from miniengine.kv_memory_pool import KVMemoryPool
from miniengine.model import CausalLM, ModelConfig
from miniengine.radix_cache import RadixCache
from miniengine.scheduler import Scheduler


MODEL_ARGS = dict(vocab_size=41, hidden_size=24, intermediate_size=40, num_hidden_layers=2,
                  num_attention_heads=6, num_key_value_heads=2, head_dim=4,
                  tie_word_embeddings=False)


def tiny_model(seed):
    model = CausalLM(ModelConfig(**MODEL_ARGS)).eval()
    rng = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for name, parameter in model.named_parameters():
            if 'norm' not in name:
                parameter.copy_(0.2 * torch.randn(parameter.shape, generator=rng))
    return model


class ReplayEngine(Engine):
    def __init__(self, settings):
        # Inject the CPU runtime instead of running the production model loader.
        self.device = 'cpu'
        self.dtype = torch.float32
        self.mode = settings.get('mode', 'paged')
        self.attention_backend = 'flash_attn'
        self.page_size = settings['page_size']
        self.chunk_size = settings['chunk_size']
        self.max_position = 256
        self.stop_token_ids = set(settings.get('stop_tokens', []))
        self.speculative_num_draft_tokens = settings['lookahead']
        self.speculative_enabled = True
        self._spec_greedy_only_logged = False
        self._spec_states = {}
        self._paged_state = {}
        self.graph_runner = None
        self._count_target_forward = False
        self.target_forward_count_total = 0
        self._draft_forward_count = 0
        self.model = self._wrap_model_counter(tiny_model(settings['seed']), is_target=True)

        self.draft_model = tiny_model(settings.get('draft_seed', settings['seed']))
        flips = settings.get('draft_flip_modulus', 0)
        if flips:
            draft_forward = self.draft_model.forward

            def occasionally_disagree(ids, positions, **kwargs):
                logits, cache = draft_forward(ids, positions, **kwargs)
                alternative = (logits.argmax(dim=-1, keepdim=True) + 7) % logits.shape[-1]
                altered = logits.clone().scatter_(-1, alternative, logits.amax(dim=-1, keepdim=True) + 1)
                return torch.where((positions % flips == 0)[..., None], altered, logits), cache

            self.draft_model.forward = occasionally_disagree
        self.draft_model = self._wrap_model_counter(self.draft_model, is_target=False)

        self.pool = None
        self.radix_cache = None
        self._kv_pool_caches = None
        if self.mode == 'paged':
            self.pool = KVMemoryPool(num_pages=settings['pool_pages'], page_size=self.page_size,
                                     num_layers=MODEL_ARGS['num_hidden_layers'],
                                     num_kv_heads=MODEL_ARGS['num_key_value_heads'],
                                     head_dim=MODEL_ARGS['head_dim'], dtype=self.dtype, device=self.device)
            self.radix_cache = RadixCache(self.pool)
            self.pool.cache = self.radix_cache
            self._kv_pool_caches = self.pool.kv_caches
            self.model.model.rotary_emb.preallocate(self.max_position, self.device, self.dtype)

    def decode_token(self, token_id):
        return str(token_id)


class Replay:
    def __init__(self, workload):
        self.settings = workload['settings']
        self.engine = ReplayEngine(self.settings)
        self.scheduler = Scheduler(self.engine, max_running=self.settings['max_running'], mode=self.engine.mode)
        self.timeline = defaultdict(list)
        for event in workload['events']:
            self.timeline[event['tick']].append(event)
        self.last_arrival = max(self.timeline, default=0)
        self.requests = {}
        self.cancelled = set()
        self.completed = set()

    def apply(self, event):
        request_id = event['id']
        if event.get('type', 'submit') == 'submit':
            request = Request(request_id=request_id, input_ids=event['prompt'].copy(),
                              sampling_params=SamplingParams(max_new_tokens=event['max_new_tokens'], temperature=0))
            self.requests[request_id] = request
            self.scheduler.add_request(request)
            return

        request = self.requests[request_id]
        if request.status == RequestStatus.FINISHED:
            return
        for group in (self.scheduler.waiting, self.scheduler.to_prefill, self.scheduler.running):
            if request in group:
                group.remove(request)
        self.cancelled.add(request_id)
        while not request.token_queue.empty():
            try:
                request.token_queue.get_nowait()
            except Empty:
                break
        self.scheduler._finish_request(request, [])

    def step(self, tick):
        for event in self.timeline[tick]:
            self.apply(event)
        self.scheduler.step()
        responses = []
        for request_id, request in self.requests.items():
            while True:
                try:
                    event = request.token_queue.get_nowait()
                except Empty:
                    break
                if event.finished:
                    self.completed.add(request_id)
                    reason = 'cancelled' if request_id in self.cancelled else 'length'
                    if reason != 'cancelled' and request.output_ids and request.output_ids[-1] in self.engine.stop_token_ids:
                        reason = 'stop'
                    responses.append({'tick': tick, 'id': request_id, 'kind': 'finish', 'reason': reason})
                else:
                    if request_id not in self.cancelled:
                        responses.append({'tick': tick, 'id': request_id, 'kind': 'token', 'token': event.token_id})
        return responses

    def done(self, tick):
        return tick >= self.last_arrival and len(self.completed) == len(self.requests)
