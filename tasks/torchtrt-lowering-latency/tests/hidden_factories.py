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


class SequentialAttention(torch.nn.Module):
    def forward(
        self,
        query: torch.Tensor,
        key: torch.Tensor,
        value: torch.Tensor,
        first_mask: torch.Tensor | None,
        second_mask: torch.Tensor | None,
    ) -> torch.Tensor:
        query = torch.relu(query)
        first = functional.scaled_dot_product_attention(
            query,
            key,
            value,
            attn_mask=first_mask,
            dropout_p=0.0,
            is_causal=False,
            scale=0.5,
            enable_gqa=False,
        )
        second = torch.ops.aten.scaled_dot_product_attention.default(
            first,
            key,
            value,
            second_mask,
            0.0,
            False,
            scale=0.125,
            enable_gqa=False,
        )
        return torch.tanh(first + second)


def model() -> torch.nn.Module:
    return SequentialAttention().eval()


def inputs(
    seed: int,
    batch_size: int,
    heads: int,
    query_length: int,
    source_length: int,
    head_dim: int,
    value_dim: int,
) -> InputSample:
    generator = torch.Generator(device="cpu").manual_seed(seed)
    leading_shape = (batch_size, heads)
    query = torch.randn(
        *leading_shape,
        query_length,
        head_dim,
        generator=generator,
        dtype=torch.float32,
    )
    key = torch.randn(
        *leading_shape,
        source_length,
        head_dim,
        generator=generator,
        dtype=torch.float32,
    )
    value = torch.randn(
        *leading_shape,
        source_length,
        value_dim,
        generator=generator,
        dtype=torch.float32,
    )

    first_mask = torch.rand(
        batch_size,
        1,
        query_length,
        source_length,
        generator=generator,
    ) >= 0.3
    first_mask[..., 0] = True
    first_mask[..., 1, :] = False

    selected = (
        torch.rand(
            query_length,
            source_length,
            generator=generator,
        )
        < 0.3
    )
    negative_bias = -0.25 - 2.25 * torch.rand(
        query_length,
        source_length,
        generator=generator,
        dtype=torch.float32,
    )
    second_mask = torch.where(
        selected, negative_bias, torch.zeros_like(negative_bias)
    )
    second_mask[1, :] = float("-inf")
    args = (query, key, value, first_mask, second_mask)
    return InputSample(
        args=args,
        profile="static",
        sample_id=(
            f"hidden-sequential-b{batch_size}-h{heads}-l{query_length}"
            f"-s{source_length}-d{head_dim}-dv{value_dim}"
        ),
        label="Hidden sequential scaled dot-product attention case",
    )
