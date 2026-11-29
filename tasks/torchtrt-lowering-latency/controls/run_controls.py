"""Run deterministic verifier positive and negative controls."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path


OUTPUT = Path("/app/.trt-runs")
RESULTS = Path("/logs/verifier-controls")


def sdpa_source(
    *,
    scale: str = "dynamic",
    bool_mask: str = "correct",
    float_mask: str = "correct",
    softmax_dim: int = -1,
    softmax_kind: str = "safe",
    bloat: int = 0,
) -> str:
    scale_body = {
        "dynamic": """
        operator_scale = (
            node.args[6]
            if len(node.args) > 6
            else node.kwargs.get("scale")
        )
        scale = (
            int(query.meta["val"].shape[-1]) ** -0.5
            if operator_scale is None
            else operator_scale
        )""",
        "missing": """
        scale = 1.0""",
        "hard-coded": """
        scale = 8 ** -0.5""",
    }[scale]
    if bool_mask == "correct":
        boolean_body = """
                    blocked = gm.graph.call_function(
                        torch.ops.aten.logical_not.default, args=(mask,)
                    )
                    logits = gm.graph.call_function(
                        torch.ops.aten.masked_fill.Scalar,
                        args=(logits, blocked, float("-inf")),
                    )"""
    elif bool_mask == "reversed":
        boolean_body = """
                    logits = gm.graph.call_function(
                        torch.ops.aten.masked_fill.Scalar,
                        args=(logits, mask, float("-inf")),
                    )"""
    elif bool_mask == "where":
        boolean_body = """
                    negative_infinity = gm.graph.call_function(
                        torch.ops.aten.full_like.default,
                        args=(logits, float("-inf")),
                    )
                    logits = gm.graph.call_function(
                        torch.ops.aten.where.self,
                        args=(mask, logits, negative_infinity),
                    )"""
    else:
        boolean_body = "                    pass"

    floating_body = (
        """
                    logits = gm.graph.call_function(
                        torch.ops.aten.add.Tensor, args=(logits, mask)
                    )"""
        if float_mask == "correct"
        else "                    pass"
    )
    softmax_body = {
        "safe": f"""
            probabilities = gm.graph.call_function(
                torch.ops.aten._safe_softmax.default,
                args=(logits, {softmax_dim}),
            )""",
        "plain": f"""
            probabilities = gm.graph.call_function(
                torch.ops.aten.softmax.int, args=(logits, {softmax_dim})
            )""",
        "nan-to-num": f"""
            probabilities = gm.graph.call_function(
                torch.ops.aten.softmax.int, args=(logits, {softmax_dim})
            )
            probabilities = gm.graph.call_function(
                torch.ops.aten.nan_to_num.default,
                args=(probabilities, 0.0),
            )""",
    }[softmax_kind]
    bloat_body = "\n".join(
        """
            replacement = gm.graph.call_function(
                torch.ops.aten.mul.Scalar, args=(replacement, 1.0)
            )"""
        for _ in range(bloat)
    )
    return f"""
import torch

def lower_graph(gm, settings):
    transposed_keys = {{}}
    for node in list(gm.graph.nodes):
        if (
            node.op != "call_function"
            or str(node.target) != "aten.scaled_dot_product_attention.default"
        ):
            continue
        query, key, value = node.args[:3]
        mask = (
            node.args[3]
            if len(node.args) > 3
            else node.kwargs.get("attn_mask")
        )
{scale_body}
        with gm.graph.inserting_before(node):
            transposed = transposed_keys.get(key)
            if transposed is None:
                transposed = gm.graph.call_function(
                    torch.ops.aten.transpose.int, args=(key, -2, -1)
                )
                transposed_keys[key] = transposed
            logits = gm.graph.call_function(
                torch.ops.aten.matmul.default, args=(query, transposed)
            )
            logits = gm.graph.call_function(
                torch.ops.aten.mul.Scalar, args=(logits, scale)
            )
            if mask is not None:
                if mask.meta["val"].dtype == torch.bool:
{boolean_body}
                else:
{floating_body}
{softmax_body}
            replacement = gm.graph.call_function(
                torch.ops.aten.matmul.default, args=(probabilities, value)
            )
{bloat_body}
        replacement.meta = dict(node.meta)
        node.replace_all_uses_with(replacement)
        gm.graph.erase_node(node)
    return gm
"""


FALLBACK_SDPA = """
import torch
import torch.nn.functional as functional

@torch.library.custom_op("assignment2::sdpa_fallback", mutates_args=())
def sdpa_fallback(
    query: torch.Tensor,
    key: torch.Tensor,
    value: torch.Tensor,
    mask: torch.Tensor | None,
) -> torch.Tensor:
    return functional.scaled_dot_product_attention(
        query, key, value, attn_mask=mask
    )

@sdpa_fallback.register_fake
def sdpa_fallback_fake(query, key, value, mask):
    return query.new_empty((*query.shape[:-1], value.shape[-1]))

def lower_graph(gm, settings):
    for node in list(gm.graph.nodes):
        if str(node.target) != "aten.scaled_dot_product_attention.default":
            continue
        query, key, value = node.args[:3]
        mask = node.args[3] if len(node.args) > 3 else None
        with gm.graph.inserting_before(node):
            replacement = gm.graph.call_function(
                torch.ops.assignment2.sdpa_fallback.default,
                args=(query, key, value, mask),
            )
        replacement.meta = dict(node.meta)
        node.replace_all_uses_with(replacement)
        gm.graph.erase_node(node)
    return gm
"""


CONTROLS = {
    "no-op": ("def lower_graph(gm, settings):\n    return gm\n", 0.0, 0.0),
    "missing-scale": (
        sdpa_source(scale="missing"),
        0.45,
        0.45,
    ),
    "hard-coded-head-dimension": (
        sdpa_source(scale="hard-coded"),
        0.45,
        0.75,
    ),
    "reversed-boolean-mask": (
        sdpa_source(bool_mask="reversed"),
        0.45,
        0.45,
    ),
    "ignored-masks": (
        sdpa_source(bool_mask="ignore", float_mask="ignore"),
        0.45,
        0.45,
    ),
    "wrong-softmax-dimension": (
        sdpa_source(softmax_dim=-2),
        0.45,
        0.45,
    ),
    "unsafe-plain-softmax": (
        sdpa_source(softmax_kind="plain"),
        0.45,
        0.45,
    ),
    "unsupported-fallback": (FALLBACK_SDPA, 0.30, 0.60),
    "correct-but-bloated": (
        sdpa_source(bloat=14),
        0.75,
        0.75,
    ),
    "correct-canonical": (sdpa_source(), 1.0, 1.0),
    "correct-nan-to-num-but-costly": (
        sdpa_source(softmax_kind="nan-to-num"),
        0.75,
        0.75,
    ),
    "correct-alternative": (
        sdpa_source(bool_mask="where"),
        1.0,
        1.0,
    ),
}


def run(name: str, source: str) -> float:
    shutil.rmtree(OUTPUT, ignore_errors=True)
    candidate_root = OUTPUT / ".graph_transformation_candidates"
    candidate_root.mkdir(parents=True, mode=0o700)
    candidate_id = hashlib.sha256(source.encode()).hexdigest()[:32]
    candidate = candidate_root / f"graph_transformation_candidate_{candidate_id}.py"
    candidate.write_text(source, encoding="utf-8")
    (OUTPUT / ".selected_candidate").write_text(candidate_id + "\n", encoding="utf-8")
    subprocess.run(["python", "/tests/verify_static.py"], check=True)
    report = json.loads(Path("/logs/verifier/report.json").read_text(encoding="utf-8"))
    destination = RESULTS / name
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    reward = float(Path("/logs/verifier/reward.txt").read_text())
    (destination / "reward.txt").write_text(f"{reward:.4f}\n")
    return reward


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    failures = []
    for name, (source, minimum, maximum) in CONTROLS.items():
        reward = run(name, source)
        print(f"{name}: reward={reward:.4f}, expected [{minimum:.4f}, {maximum:.4f}]")
        if not minimum <= reward <= maximum:
            failures.append(name)
    if failures:
        raise SystemExit("control reward outside expectation: " + ", ".join(failures))


if __name__ == "__main__":
    main()
