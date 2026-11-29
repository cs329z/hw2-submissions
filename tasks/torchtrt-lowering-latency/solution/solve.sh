#!/bin/bash
set -euo pipefail

cat > /app/submission.py <<'PY'
import torch
from torch_tensorrt.dynamo._settings import CompilationSettings
from torch_tensorrt.dynamo.lowering.passes import (
    clean_up_graph_after_modifications,
)
from torch_tensorrt.dynamo.lowering.passes._aten_lowering_pass import (
    _aten_lowering_pass,
)


@_aten_lowering_pass
def lower_graph(
    gm: torch.fx.GraphModule, settings: CompilationSettings
) -> torch.fx.GraphModule:
    transposed_keys = {}
    for node in list(gm.graph.nodes):
        if node.op != "call_function" or str(node.target) != (
            "aten.scaled_dot_product_attention.default"
        ):
            continue

        query, key, value = node.args[:3]
        attn_mask = (
            node.args[3]
            if len(node.args) > 3
            else node.kwargs.get("attn_mask")
        )
        operator_scale = (
            node.args[6]
            if len(node.args) > 6
            else node.kwargs.get("scale")
        )
        scale = (
            int(query.meta["val"].shape[-1]) ** -0.5
            if operator_scale is None
            else operator_scale
        )

        with gm.graph.inserting_before(node):
            key_transposed = transposed_keys.get(key)
            if key_transposed is None:
                key_transposed = gm.graph.call_function(
                    torch.ops.aten.transpose.int,
                    args=(key, -2, -1),
                )
                transposed_keys[key] = key_transposed
            logits = gm.graph.call_function(
                torch.ops.aten.matmul.default,
                args=(query, key_transposed),
            )
            logits = gm.graph.call_function(
                torch.ops.aten.mul.Scalar,
                args=(logits, scale),
            )
            if attn_mask is not None:
                mask_dtype = attn_mask.meta["val"].dtype
                if mask_dtype == torch.bool:
                    blocked = gm.graph.call_function(
                        torch.ops.aten.logical_not.default,
                        args=(attn_mask,),
                    )
                    logits = gm.graph.call_function(
                        torch.ops.aten.masked_fill.Scalar,
                        args=(logits, blocked, float("-inf")),
                    )
                else:
                    logits = gm.graph.call_function(
                        torch.ops.aten.add.Tensor,
                        args=(logits, attn_mask),
                    )
            probabilities = gm.graph.call_function(
                torch.ops.aten._safe_softmax.default,
                args=(logits, -1),
            )
            replacement = gm.graph.call_function(
                torch.ops.aten.matmul.default,
                args=(probabilities, value),
            )

        replacement.meta = dict(node.meta)
        node.replace_all_uses_with(replacement)
        gm.graph.erase_node(node)

    clean_up_graph_after_modifications(gm)
    return gm
PY

trt-agent candidate /app/submission.py
