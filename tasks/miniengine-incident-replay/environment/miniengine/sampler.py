"""
Token sampling utilities.

Supports greedy, temperature scaling, top-k, top-p (nucleus), and
repetition penalty.  All functions operate on a (batch=1, vocab) logits
tensor on GPU and return a single Python int token id.
"""

import torch
from miniengine.core import SamplingParams


def apply_repetition_penalty(
    logits: torch.Tensor,
    output_ids: list[int],
    penalty: float,
) -> torch.Tensor:
    """Penalize tokens that already appeared in the output."""
    if penalty == 1.0 or not output_ids:
        return logits
    token_ids = torch.tensor(output_ids, device=logits.device)
    scores = torch.gather(logits, -1, token_ids.unsqueeze(0))
    # Reduce probability of already-seen tokens
    scores = torch.where(scores > 0, scores / penalty, scores * penalty)
    logits.scatter_(-1, token_ids.unsqueeze(0), scores)
    return logits


def sample_token(
    logits: torch.Tensor,
    params: SamplingParams,
    output_ids: list[int] | None = None,
) -> int:
    """
    Sample one token from logits using the given SamplingParams.

    Args:
        logits: shape (1, vocab_size), raw model output on the last position
        params: sampling configuration
        output_ids: previously generated tokens (for repetition penalty)

    Returns:
        A single token id (int).
    """
    probs = sampling_probs(logits, params, output_ids)
    return sample_from_probs(probs).item()


def sample_token_tensor(
    logits: torch.Tensor,
    params: SamplingParams,
    output_ids: list[int] | None = None,
) -> torch.Tensor:
    """Like ``sample_token`` but returns a ``(1,)`` tensor on device."""
    probs = sampling_probs(logits, params, output_ids)
    return sample_from_probs(probs)


def sampling_probs(
    logits: torch.Tensor,
    params: SamplingParams,
    output_ids: list[int] | None = None,
) -> torch.Tensor:
    """Return the final sampling distribution after all transforms."""
    logits = logits.clone()

    if output_ids:
        logits = apply_repetition_penalty(logits, output_ids, params.repetition_penalty)

    if params.temperature == 0:
        out = torch.zeros_like(logits)
        argmax_idx = logits.argmax(dim=-1, keepdim=True)
        out.scatter_(-1, argmax_idx, 1.0)
        return out

    logits = logits / params.temperature

    if params.top_k > 0:
        k = min(params.top_k, logits.size(-1))
        threshold = torch.topk(logits, k, dim=-1).values[..., -1, None]
        logits = logits.masked_fill(logits < threshold, float("-inf"))

    if 0 < params.top_p < 1.0:
        sorted_logits, sorted_indices = torch.sort(logits, descending=True, dim=-1)
        cumulative_probs = torch.cumsum(torch.softmax(sorted_logits, dim=-1), dim=-1)
        mask = cumulative_probs - torch.softmax(sorted_logits, dim=-1) >= params.top_p
        sorted_logits = sorted_logits.masked_fill(mask, float("-inf"))
        logits = sorted_logits.scatter(-1, sorted_indices, sorted_logits)

    return torch.softmax(logits, dim=-1)


def sample_from_probs(probs: torch.Tensor) -> torch.Tensor:
    """Sample token ids from a ``(batch, vocab)`` probability tensor."""
    return torch.multinomial(probs, num_samples=1).squeeze(-1)
