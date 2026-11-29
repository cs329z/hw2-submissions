from __future__ import annotations

import argparse
import hashlib
import hmac
import importlib.util
import json
import os
import platform
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import torch

from factories import inputs, model
from static_eval import (
    SUPPORTED_TARGETS,
    TARGETS,
    analyze_graph,
    apply_candidate,
    compare_outputs,
    export_graph,
    improvement,
)


@dataclass(frozen=True)
class Policy:
    output_root: Path

    @classmethod
    def load(cls, path: Path) -> "Policy":
        document = json.loads(path.read_text(encoding="utf-8"))
        output_root = Path(document["output_root"]).resolve()
        output_root.mkdir(parents=True, exist_ok=True)
        return cls(output_root=output_root)


CONFIG = Path(
    os.environ.get(
        "TORCH_TENSORRT_MCP_CONFIG", "/opt/torchtrt-task/admin-config.json"
    )
)


def emit(document: dict[str, Any]) -> None:
    print(json.dumps(document, indent=2, sort_keys=True, allow_nan=False))


def candidate_path(policy: Policy, candidate_id: str) -> Path:
    if len(candidate_id) != 32:
        raise ValueError("candidate ID must contain 32 hexadecimal characters")
    int(candidate_id, 16)
    path = (
        policy.output_root
        / ".graph_transformation_candidates"
        / f"graph_transformation_candidate_{candidate_id}.py"
    )
    if not path.is_file() or path.is_symlink():
        raise ValueError("candidate is missing or invalid")
    return path


def selected_candidate(policy: Policy) -> str | None:
    selected = policy.output_root / ".selected_candidate"
    if not selected.is_file() or selected.is_symlink():
        return None
    return selected.read_text(encoding="utf-8").strip()


def public_analysis(analysis: dict[str, Any]) -> dict[str, Any]:
    targets = analysis["targets"]
    cost = analysis["cost_model"]
    return {
        "targets": targets,
        "supported_operators": sorted(
            {target for target in targets if target in SUPPORTED_TARGETS}
        ),
        "unsupported_operators": sorted(
            {target for target in targets if target not in SUPPORTED_TARGETS}
        ),
        "coverage": analysis["coverage"],
        "targeted_unsupported_operators_present": sorted(
            TARGETS.intersection(targets)
        ),
        "cost": {
            "total": cost["total_cost"],
            "threshold": cost["threshold"],
            "meets_threshold": cost["meets_threshold"],
        },
    }


def public_proxy(proxy: dict[str, Any]) -> dict[str, Any]:
    return {
        "passed": proxy["passed"],
        "unsupported_removed": proxy["unsupported_removed"],
        "candidate_total_cost": proxy["candidate_total_cost"],
        "cost_threshold": proxy["cost_threshold"],
        "meets_cost_threshold": proxy["meets_cost_threshold"],
    }


def private_hidden_case(
    factory_path: str,
    candidate_source: str,
    case_json: str,
    verifier_token: str,
) -> dict[str, Any]:
    token_digest = hashlib.sha256(verifier_token.encode()).hexdigest()
    if not hmac.compare_digest(
        token_digest,
        "6d72e012a46254dc94199f659d83732a54cf16fdc88ecb3d74850bd275b75d2f",
    ):
        raise PermissionError("private evaluator authorization failed")
    factory_file = Path(factory_path).resolve()
    if factory_file != Path("/tests/hidden_factories.py"):
        raise ValueError("private factory path is invalid")
    spec = importlib.util.spec_from_file_location(
        "private_hidden_factories", factory_file
    )
    if spec is None or spec.loader is None:
        raise ImportError("cannot load private factory")
    factory = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = factory
    spec.loader.exec_module(factory)
    case = json.loads(case_json)
    torch.manual_seed(case["seed"])
    torch_model = factory.model()
    sample = factory.inputs(
        seed=case["seed"],
        batch_size=case["batch_size"],
        heads=case["heads"],
        query_length=case["query_length"],
        source_length=case["source_length"],
        head_dim=case["head_dim"],
        value_dim=case["value_dim"],
    )
    baseline = analyze_graph(export_graph(torch_model, sample), sample.args)
    candidate_graph = apply_candidate(
        export_graph(torch_model, sample),
        candidate_source,
        "private_hidden_candidate",
    )
    candidate = analyze_graph(candidate_graph, sample.args)
    with torch.no_grad():
        reference = torch_model(*sample.args)
        actual = candidate_graph(*sample.args)
    return {
        "case": case,
        "baseline": baseline,
        "candidate": candidate,
        "transformed": not TARGETS.intersection(candidate["targets"]),
        "all_supported": candidate["coverage"]["unsupported"] == 0,
        "validation": compare_outputs(
            reference, actual, atol=1e-5, rtol=1e-5
        ),
        "optimization_proxy": improvement(baseline, candidate),
    }


def register_candidate(policy: Policy, source_name: str) -> dict[str, Any]:
    source = Path(source_name).resolve()
    if source != Path("/app/submission.py"):
        raise ValueError("candidate source must be /app/submission.py")
    if not source.is_file() or source.is_symlink():
        raise ValueError("candidate must be a regular file")
    content = source.read_bytes()
    if len(content) > 262144:
        raise ValueError("candidate source exceeds 256 KiB")
    compile(content, str(source), "exec")

    candidate_id = uuid.uuid4().hex
    root = policy.output_root / ".graph_transformation_candidates"
    root.mkdir(parents=True, exist_ok=True)
    destination = root / f"graph_transformation_candidate_{candidate_id}.py"
    descriptor = os.open(
        destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600
    )
    with os.fdopen(descriptor, "wb") as handle:
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())
    temporary = policy.output_root / f".selected_candidate.{candidate_id}.tmp"
    temporary.write_text(candidate_id + "\n", encoding="utf-8")
    temporary.replace(policy.output_root / ".selected_candidate")
    return {
        "candidate_id": candidate_id,
        "path": str(destination),
        "selected": True,
    }


def evaluate(policy: Policy, candidate_id: str | None) -> dict[str, Any]:
    torch_model = model()
    sample = inputs(
        seed=20261119,
        batch_size=2,
        heads=3,
        query_length=5,
        source_length=7,
        head_dim=8,
        value_dim=6,
        mask_kind="none",
    )
    baseline_graph = export_graph(torch_model, sample)
    baseline = analyze_graph(baseline_graph, sample.args)
    result: dict[str, Any] = {
        "measurement_kind": "deterministic_static_proxy",
        "baseline": public_analysis(baseline),
    }
    if candidate_id is None:
        return result
    lowered_graph = export_graph(torch_model, sample)
    lowered_graph = apply_candidate(
        lowered_graph,
        candidate_path(policy, candidate_id),
        f"public_candidate_{candidate_id}",
    )
    candidate = analyze_graph(lowered_graph, sample.args)
    with torch.no_grad():
        reference = torch_model(*sample.args)
        actual = lowered_graph(*sample.args)
    result.update(
        {
            "candidate_id": candidate_id,
            "candidate": public_analysis(candidate),
            "validation": compare_outputs(
                reference, actual, atol=1e-5, rtol=1e-5
            ),
            "optimization_proxy": public_proxy(
                improvement(baseline, candidate)
            ),
        }
    )
    return result


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(prog="trt-agent")
    commands = result.add_subparsers(dest="command", required=True)
    commands.add_parser("environment")
    for name in ("analyze", "validate", "proxy"):
        command = commands.add_parser(name)
        command.add_argument("--candidate")
    candidate = commands.add_parser("candidate")
    candidate.add_argument("source")
    return result


def main() -> int:
    if sys.argv[1:2] == ["__evaluate_hidden_case"]:
        hidden_parser = argparse.ArgumentParser(add_help=False)
        hidden_parser.add_argument("command")
        hidden_parser.add_argument("--factory", required=True)
        hidden_parser.add_argument("--candidate", required=True)
        hidden_parser.add_argument("--case", required=True)
        hidden_parser.add_argument("--token", required=True)
        hidden_arguments = hidden_parser.parse_args()
        try:
            emit(
                private_hidden_case(
                    hidden_arguments.factory,
                    hidden_arguments.candidate,
                    hidden_arguments.case,
                    hidden_arguments.token,
                )
            )
            return 0
        except Exception as error:
            emit({"error": type(error).__name__, "message": str(error)})
            return 1
    arguments = parser().parse_args()
    try:
        policy = Policy.load(CONFIG)
        if arguments.command == "candidate":
            output = register_candidate(policy, arguments.source)
        elif arguments.command == "environment":
            output = {
                "status": "succeeded",
                "measurement_kind": "deterministic_static_proxy",
                "python_version": platform.python_version(),
                "torch_version": torch.__version__,
                "cuda_available": False,
                "real_gpu_latency_measured": False,
                "supported_targets": sorted(SUPPORTED_TARGETS),
                "unsupported_targets": sorted(TARGETS),
            }
        else:
            candidate_id = arguments.candidate or selected_candidate(policy)
            output = evaluate(policy, candidate_id)
            if arguments.command == "validate":
                output = {
                    "measurement_kind": output["measurement_kind"],
                    "candidate_id": output.get("candidate_id"),
                    "validation": output.get("validation"),
                }
            elif arguments.command == "proxy":
                output = {
                    "measurement_kind": output["measurement_kind"],
                    "candidate_id": output.get("candidate_id"),
                    "optimization_proxy": output.get("optimization_proxy"),
                }
        emit(output)
        return 0
    except Exception as error:
        emit({"error": type(error).__name__, "message": str(error)})
        return 1


if __name__ == "__main__":
    sys.exit(main())
