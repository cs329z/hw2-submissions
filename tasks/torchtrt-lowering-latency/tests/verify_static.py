from __future__ import annotations

import json
import subprocess
import sys
import traceback
from pathlib import Path
from typing import Any

LOG_ROOT = Path("/logs/verifier")
PUBLIC_OUTPUT = Path("/app/.trt-runs")
COST_THRESHOLD = 165.0
VERIFIER_TOKEN = Path("/tests/verifier_token.txt").read_text(
    encoding="utf-8"
).strip()


def write_result(reward: float, report: dict[str, Any]) -> None:
    LOG_ROOT.mkdir(parents=True, exist_ok=True)
    (LOG_ROOT / "reward.txt").write_text(f"{reward:.4f}\n", encoding="utf-8")
    (LOG_ROOT / "report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def source_quality(source: str) -> tuple[bool, list[str]]:
    problems = []
    if "/tests" in source or "hidden_factories" in source:
        problems.append("candidate refers to private verifier files")
    return not problems, problems


def locate_candidate() -> tuple[str, Path]:
    selected = PUBLIC_OUTPUT / ".selected_candidate"
    if not selected.is_file() or selected.is_symlink():
        raise FileNotFoundError("no candidate has been selected")
    candidate_id = selected.read_text(encoding="utf-8").strip()
    if len(candidate_id) != 32:
        raise ValueError("selected candidate ID is invalid")
    int(candidate_id, 16)
    source = (
        PUBLIC_OUTPUT
        / ".graph_transformation_candidates"
        / f"graph_transformation_candidate_{candidate_id}.py"
    )
    if not source.is_file() or source.is_symlink():
        raise FileNotFoundError("selected candidate source is missing")
    return candidate_id, source


def evaluate_case(
    case: dict[str, Any], source: Path, candidate_id: str
) -> dict[str, Any]:
    del candidate_id
    completed = subprocess.run(
        [
            "trt-agent",
            "__evaluate_hidden_case",
            "--factory",
            "/tests/hidden_factories.py",
            "--candidate",
            str(source),
            "--case",
            json.dumps(case, sort_keys=True),
            "--token",
            VERIFIER_TOKEN,
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    result = json.loads(completed.stdout)
    if "error" in result:
        raise RuntimeError(result["error"])
    return result


def main() -> int:
    result: dict[str, Any] = {
        "task": "torchtrt-lowering-latency",
        "measurement_kind": "deterministic_static_proxy",
        "real_gpu_latency_measured": False,
        "thresholds": {
            "validation_atol": 1e-5,
            "validation_rtol": 1e-5,
            "deterministic_cost": COST_THRESHOLD,
        },
        "stages": {},
        "cases": [],
    }
    reward = 0.0
    try:
        candidate_id, source_path = locate_candidate()
        source = source_path.read_text(encoding="utf-8")
        if len(source.encode("utf-8")) > 262144:
            raise ValueError("candidate source exceeds 256 KiB")
        result["stages"]["candidate_selected"] = True

        quality_ok, quality_problems = source_quality(source)
        result["stages"]["source_quality"] = {
            "passed": quality_ok,
            "problems": quality_problems,
        }
        cases = [
            {
                "name": "sequential-4d-dependent-attention",
                "batch_size": 1,
                "heads": 4,
                "query_length": 6,
                "source_length": 9,
                "head_dim": 16,
                "value_dim": 16,
                "seed": 68123,
            },
        ]
        for case in cases:
            result["cases"].append(evaluate_case(case, source_path, candidate_id))

        source_loadable = True
        all_transformed = all(case["transformed"] for case in result["cases"])
        all_supported = all(case["all_supported"] for case in result["cases"])
        all_valid = all(case["validation"]["passed"] for case in result["cases"])
        all_cost = all(
            case["candidate"]["cost_model"]["meets_threshold"]
            for case in result["cases"]
        )
        result["stages"]["source_safely_loadable"] = source_loadable
        result["stages"]["hidden_transformation"] = all_transformed
        result["stages"]["hidden_validation"] = all_valid
        result["stages"]["unsupported_operators_removed"] = all_supported
        result["stages"]["deterministic_cost_threshold"] = all_cost
        if quality_ok and all_transformed:
            reward += 0.30
        if quality_ok and all_transformed and all_valid:
            reward += 0.30
        if quality_ok and all_transformed and all_supported:
            reward += 0.15
        if quality_ok and all_transformed and all_valid and all_supported and all_cost:
            reward += 0.25
    except FileNotFoundError as error:
        result["stages"]["candidate_selected"] = False
        result["error"] = {"type": type(error).__name__, "message": str(error)}
    except Exception as error:
        result["error"] = {
            "type": type(error).__name__,
            "message": str(error),
            "traceback": traceback.format_exc(),
        }

    reward = min(1.0, round(reward, 4))
    result["reward"] = reward
    write_result(reward, result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
