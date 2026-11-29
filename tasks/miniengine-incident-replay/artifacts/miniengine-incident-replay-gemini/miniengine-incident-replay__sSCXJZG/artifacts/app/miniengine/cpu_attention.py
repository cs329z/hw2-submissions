"""CPU implementation of MiniEngine's paged varlen attention boundary."""

import torch
import torch.nn.functional as F


def flash_attn_varlen_func(q, k_pool, v_pool, *, cu_seqlens_q, cu_seqlens_k,
                           max_seqlen_q, max_seqlen_k, causal, block_table):
    """Gather each row's physical KV pages and evaluate its logical attention."""
    page_size = k_pool.shape[1]
    groups = q.shape[1] // k_pool.shape[2]
    q_ends = cu_seqlens_q.tolist()
    k_ends = cu_seqlens_k.tolist()
    rows = []
    for row, (start, end) in enumerate(zip(q_ends, q_ends[1:])):
        length = k_ends[row + 1] - k_ends[row]
        count = (length + page_size - 1) // page_size
        pages = block_table[row, :count].long()
        k = k_pool[pages].flatten(0, 1)[:length].repeat_interleave(groups, dim=1)
        v = v_pool[pages].flatten(0, 1)[:length].repeat_interleave(groups, dim=1)
        query = q[start:end].transpose(0, 1)
        mask = None
        if causal:
            keys = torch.arange(length)
            positions = torch.arange(length - (end - start), length)
            mask = keys[None, :] <= positions[:, None]
        out = F.scaled_dot_product_attention(query, k.transpose(0, 1), v.transpose(0, 1), attn_mask=mask)
        rows.append(out.transpose(0, 1))
    return torch.cat(rows, dim=0)
