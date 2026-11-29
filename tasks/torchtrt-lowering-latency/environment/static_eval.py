from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any

import torch
from torch.fx.passes.shape_prop import ShapeProp


TARGETS = {"aten.scaled_dot_product_attention.default"}
SUPPORTED_TARGETS = {
    "aten._safe_softmax.default",
    "aten.abs.default",
    "aten.add.Tensor",
    "aten.clamp.default",
    "aten.cos.default",
    "aten.div.Tensor",
    "aten.exp.default",
    "aten.full_like.default",
    "aten.gelu.default",
    "aten.logical_not.default",
    "aten.masked_fill.Scalar",
    "aten.masked_fill.Tensor",
    "aten.matmul.default",
    "aten.mul.Scalar",
    "aten.mul.Tensor",
    "aten.nan_to_num.default",
    "aten.neg.default",
    "aten.permute.default",
    "aten.relu.default",
    "aten.sigmoid.default",
    "aten.sin.default",
    "aten.softmax.int",
    "aten.sub.Tensor",
    "aten.tanh.default",
    "aten.tril.default",
    "aten.transpose.int",
    "aten.where.self",
}

COST_THRESHOLD = 165.0


def export_graph(model: torch.nn.Module, sample: Any) -> torch.fx.GraphModule:
    return torch.export.export(model, sample.args).module()


def load_candidate(path: str | Path, module_name: str) -> Any:
    if module_name in sys.modules:
        lowering = getattr(sys.modules[module_name], "lower_graph", None)
        if callable(lowering):
            return lowering
    source = Path(path)
    spec = importlib.util.spec_from_file_location(module_name, source)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot import candidate from {source}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    lowering = getattr(module, "lower_graph", None)
    if not callable(lowering):
        raise TypeError("candidate must define lower_graph")
    return lowering


def apply_candidate(
    graph_module: torch.fx.GraphModule,
    candidate_path: str | Path,
    module_name: str,
) -> torch.fx.GraphModule:
    lowering = load_candidate(candidate_path, module_name)
    lowered = lowering(graph_module, None)
    if lowered is not graph_module:
        graph_module = lowered
    graph_module.graph.lint()
    graph_module.recompile()
    return graph_module


def _metadata_values(metadata: Any) -> list[Any]:
    if hasattr(metadata, "shape") and hasattr(metadata, "dtype"):
        return [metadata]
    if isinstance(metadata, (tuple, list)):
        result = []
        for item in metadata:
            result.extend(_metadata_values(item))
        return result
    return [metadata]


def _tensor_numel(node: torch.fx.Node) -> int:
    metadata = node.meta.get("tensor_meta")
    total = 0
    for item in _metadata_values(metadata):
        shape = getattr(item, "shape", None)
        if shape is not None:
            numel = 1
            for dimension in shape:
                numel *= int(dimension)
            total += numel
    return total


def _tensor_bytes(node: torch.fx.Node) -> int:
    target = str(node.target)
    if target in {"aten.permute.default", "aten.transpose.int"}:
        return 0
    metadata = node.meta.get("tensor_meta")
    total = 0
    for item in _metadata_values(metadata):
        shape = getattr(item, "shape", None)
        dtype = getattr(item, "dtype", None)
        if shape is None or dtype is None:
            continue
        numel = 1
        for dimension in shape:
            numel *= int(dimension)
        total += numel * torch.empty((), dtype=dtype).element_size()
    return total


def _first_input_numel(node: torch.fx.Node) -> int:
    def visit(value: Any) -> int:
        if isinstance(value, torch.fx.Node):
            return _tensor_numel(value)
        if isinstance(value, (tuple, list)):
            for item in value:
                result = visit(item)
                if result:
                    return result
        return 0

    return visit(node.args)


def _peak_temporary_bytes(nodes: list[torch.fx.Node]) -> int:
    positions = {node: index for index, node in enumerate(nodes)}
    last_uses = {
        node: max(
            [positions[user] for user in node.users if user in positions],
            default=positions[node],
        )
        for node in nodes
    }
    peak = 0
    for index in range(len(nodes)):
        live = sum(
            _tensor_bytes(node)
            for node in nodes
            if positions[node] <= index <= last_uses[node]
        )
        peak = max(peak, live)
    return peak


def analyze_graph(
    graph_module: torch.fx.GraphModule,
    sample_args: tuple[torch.Tensor, ...] | None = None,
) -> dict[str, Any]:
    operator_costs = {
        "aten._safe_softmax.default": 9.0,
        "aten.abs.default": 1.0,
        "aten.add.Tensor": 1.0,
        "aten.clamp.default": 1.0,
        "aten.cos.default": 6.0,
        "aten.div.Tensor": 1.0,
        "aten.exp.default": 6.0,
        "aten.full_like.default": 1.0,
        "aten.gelu.default": 6.0,
        "aten.logical_not.default": 0.25,
        "aten.masked_fill.Scalar": 1.0,
        "aten.masked_fill.Tensor": 1.0,
        "aten.mul.Scalar": 1.0,
        "aten.mul.Tensor": 1.0,
        "aten.nan_to_num.default": 1.0,
        "aten.neg.default": 1.0,
        "aten.permute.default": 0.0,
        "aten.relu.default": 2.0,
        "aten.sigmoid.default": 6.0,
        "aten.sin.default": 6.0,
        "aten.softmax.int": 8.0,
        "aten.sub.Tensor": 1.0,
        "aten.tanh.default": 6.0,
        "aten.tril.default": 1.0,
        "aten.transpose.int": 0.0,
        "aten.where.self": 1.0,
    }
    if sample_args is not None:
        ShapeProp(graph_module).propagate(*sample_args)

    nodes = [
        node
        for node in graph_module.graph.nodes
        if node.op in {"call_function", "call_method", "call_module"}
        and not (node.op == "call_module" and node.target == "_guards_fn")
    ]
    targets = [str(node.target) for node in nodes]
    supported = [
        node.op == "call_function" and target in SUPPORTED_TARGETS
        for node, target in zip(nodes, targets)
    ]
    segments = 0
    in_segment = False
    for assigned in supported:
        if assigned and not in_segment:
            segments += 1
        in_segment = assigned
    boundaries = sum(left != right for left, right in zip(supported, supported[1:]))
    reference_numel = (
        int(sample_args[0].numel()) if sample_args and sample_args[0].numel() else 1
    )
    reference_bytes = (
        int(sample_args[0].numel() * sample_args[0].element_size())
        if sample_args and sample_args[0].numel()
        else 1
    )
    operator_breakdown = []
    operator_cost = 0.0
    for node, target in zip(nodes, targets):
        base_cost = operator_costs.get(target, 0.0)
        work_numel = _tensor_numel(node)
        work_units = work_numel / reference_numel
        launch_cost = 20.0 if target == "aten.matmul.default" else 0.0
        if target == "aten.matmul.default":
            base_cost = 8.0
        cost = launch_cost + base_cost * work_units
        operator_cost += cost
        operator_breakdown.append(
            {
                "target": target,
                "launch_cost": launch_cost,
                "base_cost": base_cost,
                "work_units": round(work_units, 6),
                "cost": round(cost, 6),
            }
        )
    unsupported_cost = (len(targets) - sum(supported)) * 1000.0
    boundary_cost = boundaries * 100.0
    segment_cost = max(0, segments - 1) * 50.0
    peak_temporary_bytes = _peak_temporary_bytes(nodes)
    temporary_tensor_cost = peak_temporary_bytes / reference_bytes * 4.0
    graph_growth_cost = max(0, len(targets) - 10) * 5.0
    total_cost = (
        operator_cost
        + unsupported_cost
        + boundary_cost
        + segment_cost
        + temporary_tensor_cost
        + graph_growth_cost
    )
    return {
        "measurement_kind": "deterministic_static_proxy",
        "targets": targets,
        "coverage": {
            "total": len(targets),
            "eligible": sum(supported),
            "assigned": sum(supported),
            "unsupported": len(targets) - sum(supported),
        },
        "partition_proxy": {
            "supported_segments": segments,
            "support_boundaries": boundaries,
        },
        "targeted_operators_present": sorted(TARGETS.intersection(targets)),
        "cost_model": {
            "operator_cost": round(operator_cost, 6),
            "unsupported_operator_cost": round(unsupported_cost, 6),
            "partition_boundary_cost": round(boundary_cost, 6),
            "extra_supported_segment_cost": round(segment_cost, 6),
            "temporary_tensor_cost": round(temporary_tensor_cost, 6),
            "graph_growth_cost": round(graph_growth_cost, 6),
            "peak_temporary_bytes": peak_temporary_bytes,
            "total_cost": round(total_cost, 6),
            "threshold": COST_THRESHOLD,
            "meets_threshold": total_cost <= COST_THRESHOLD,
            "operator_breakdown": operator_breakdown,
        },
    }


def compare_outputs(
    reference: Any, candidate: Any, atol: float, rtol: float
) -> dict[str, Any]:
    if not isinstance(reference, torch.Tensor) or not isinstance(
        candidate, torch.Tensor
    ):
        return {"passed": False, "reason": "outputs must be tensors"}
    difference = (reference - candidate).abs()
    finite_difference = bool(torch.isfinite(difference).all())
    return {
        "passed": bool(torch.allclose(reference, candidate, atol=atol, rtol=rtol)),
        "max_absolute_error": (
            float(difference.max().item()) if finite_difference else None
        ),
        "mean_absolute_error": (
            float(difference.mean().item()) if finite_difference else None
        ),
        "finite_difference": finite_difference,
        "shape": list(candidate.shape),
    }


def improvement(baseline: dict[str, Any], candidate: dict[str, Any]) -> dict[str, Any]:
    baseline_coverage = baseline["coverage"]
    candidate_coverage = candidate["coverage"]
    baseline_partition = baseline["partition_proxy"]
    candidate_partition = candidate["partition_proxy"]
    baseline_cost = baseline["cost_model"]["total_cost"]
    candidate_cost = candidate["cost_model"]["total_cost"]
    passed = (
        candidate_coverage["unsupported"] == 0
        and candidate_coverage["assigned"] > baseline_coverage["assigned"]
        and candidate_partition["supported_segments"]
        < baseline_partition["supported_segments"]
        and candidate_partition["support_boundaries"]
        < baseline_partition["support_boundaries"]
        and candidate_cost <= COST_THRESHOLD
    )
    return {
        "passed": passed,
        "measurement_kind": "deterministic_static_proxy",
        "unsupported_removed": (
            baseline_coverage["unsupported"] - candidate_coverage["unsupported"]
        ),
        "assigned_nodes_added": (
            candidate_coverage["assigned"] - baseline_coverage["assigned"]
        ),
        "computational_node_delta": (
            candidate_coverage["total"] - baseline_coverage["total"]
        ),
        "supported_segments_removed": (
            baseline_partition["supported_segments"]
            - candidate_partition["supported_segments"]
        ),
        "support_boundaries_removed": (
            baseline_partition["support_boundaries"]
            - candidate_partition["support_boundaries"]
        ),
        "baseline_total_cost": baseline_cost,
        "candidate_total_cost": candidate_cost,
        "cost_reduction": round(baseline_cost - candidate_cost, 6),
        "cost_ratio": round(candidate_cost / baseline_cost, 6),
        "cost_threshold": COST_THRESHOLD,
        "meets_cost_threshold": candidate_cost <= COST_THRESHOLD,
        "candidate_cost_breakdown": candidate["cost_model"],
    }
