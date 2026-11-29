from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import torch
import torch.nn.functional as functional


@dataclass(frozen=True)
class InputSample:
    args: tuple[Any, ...]
    profile: str
    sample_id: str
    label: str


class AttentionModel(torch.nn.Module):
    def forward(
        self,
        query: torch.Tensor,
        key: torch.Tensor,
        value: torch.Tensor,
        attn_mask: torch.Tensor | None,
    ) -> torch.Tensor:
        query = torch.relu(query)
        attended = functional.scaled_dot_product_attention(
            query,
            key,
            value,
            attn_mask=attn_mask,
            dropout_p=0.0,
            is_causal=False,
            scale=None,
            enable_gqa=False,
        )
        return torch.tanh(attended)


def model() -> AttentionModel:
    return AttentionModel().eval()


def inputs(
    seed: int,
    batch_size: int = 2,
    heads: int = 3,
    query_length: int = 5,
    source_length: int = 7,
    head_dim: int = 8,
    value_dim: int = 6,
    mask_kind: str = "none",
) -> InputSample:
    generator = torch.Generator(device="cpu").manual_seed(seed)
    query = torch.randn(
        batch_size,
        heads,
        query_length,
        head_dim,
        generator=generator,
        dtype=torch.float32,
    )
    key = torch.randn(
        batch_size,
        heads,
        source_length,
        head_dim,
        generator=generator,
        dtype=torch.float32,
    )
    value = torch.randn(
        batch_size,
        heads,
        source_length,
        value_dim,
        generator=generator,
        dtype=torch.float32,
    )
    if mask_kind == "none":
        attn_mask = None
    elif mask_kind == "bool":
        attn_mask = (
            torch.rand(
                batch_size,
                1,
                query_length,
                source_length,
                generator=generator,
            )
            > 0.25
        )
        attn_mask[..., 0] = True
    elif mask_kind == "additive":
        blocked = (
            torch.rand(
                1,
                heads,
                query_length,
                source_length,
                generator=generator,
            )
            < 0.25
        )
        attn_mask = torch.zeros(
            1, heads, query_length, source_length, dtype=torch.float32
        )
        attn_mask.masked_fill_(blocked, float("-inf"))
        attn_mask[..., 0] = 0.0
    else:
        raise ValueError(f"unknown mask kind: {mask_kind}")
    return InputSample(
        args=(query, key, value, attn_mask),
        profile="static",
        sample_id=(
            f"attention-b{batch_size}-h{heads}-l{query_length}"
            f"-s{source_length}-d{head_dim}-dv{value_dim}-{mask_kind}"
        ),
        label="Scaled dot-product attention with representative inputs",
    )
