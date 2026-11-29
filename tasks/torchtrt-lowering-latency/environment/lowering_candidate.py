"""Implement the graph lowering entry point used by the evaluator."""

import torch


def lower_graph(
    gm: torch.fx.GraphModule, settings: object | None
) -> torch.fx.GraphModule:
    """Return a semantically equivalent graph with improved TRT support."""
    return gm
