from __future__ import annotations

import torch


def clean_up_graph_after_modifications(
    graph_module: torch.fx.GraphModule,
) -> torch.fx.GraphModule:
    graph_module.graph.eliminate_dead_code()
    graph_module.graph.lint()
    graph_module.recompile()
    return graph_module


__all__ = ["clean_up_graph_after_modifications"]
