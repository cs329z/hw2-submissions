#!/usr/bin/env python3
"""Differential grader: runs every hidden case against /app/mixpanel.js and compares the
normalized requests with the outputs recorded from the real Mixpanel Swift SDK 6.8.0.

reward = sum over categories of (category weight x fraction of that category's cases passed)
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

TESTS = Path(__file__).resolve().parent
IMPL = os.environ.get("MIXPANEL_IMPL", "/app/mixpanel.js")
LOGS = Path(os.environ.get("VERIFIER_LOGS", "/logs/verifier"))
CASE_TIMEOUT_SEC = 20


def same(a, b) -> bool:
    """Structural JSON equality: object key order is ignored, array order is not, booleans are
    never equal to numbers, and integers equal floats of the same value."""
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    return type(a) is type(b) and a == b


def first_difference(expected, actual, path="$") -> str | None:
    if same(expected, actual):
        return None
    if isinstance(expected, dict) and isinstance(actual, dict):
        for k in sorted(expected.keys() - actual.keys()):
            return f"{path}.{k}: missing (expected {json.dumps(expected[k])[:120]})"
        for k in sorted(actual.keys() - expected.keys()):
            return f"{path}.{k}: unexpected key (got {json.dumps(actual[k])[:120]})"
        for k in expected:
            d = first_difference(expected[k], actual[k], f"{path}.{k}")
            if d:
                return d
    if isinstance(expected, list) and isinstance(actual, list):
        if len(expected) != len(actual):
            return f"{path}: expected {len(expected)} items, got {len(actual)}"
        for i, (x, y) in enumerate(zip(expected, actual)):
            d = first_difference(x, y, f"{path}[{i}]")
            if d:
                return d
    return (
        f"{path}: expected {json.dumps(expected)[:120]}, got {json.dumps(actual)[:120]}"
    )


def run_case(case: dict) -> tuple[list | None, str | None]:
    env = {**os.environ, "MIXPANEL_IMPL": IMPL}
    try:
        proc = subprocess.run(
            ["node", str(TESTS / "runner.js")],
            input=json.dumps(
                {k: case[k] for k in ("config", "responses", "operations") if k in case}
            ),
            capture_output=True,
            text=True,
            timeout=CASE_TIMEOUT_SEC,
            env=env,
        )
    except subprocess.TimeoutExpired:
        return None, f"timed out after {CASE_TIMEOUT_SEC}s"
    if proc.returncode != 0:
        return None, f"runner exited {proc.returncode}: {proc.stderr.strip()[-300:]}"
    try:
        return json.loads(proc.stdout)["requests"], None
    except (ValueError, KeyError) as e:
        return None, f"invalid runner output: {e}"


def main() -> int:
    spec = json.loads((TESTS / "fixtures" / "cases.json").read_text())
    expected_all = json.loads((TESTS / "fixtures" / "expected.json").read_text())
    weights = spec["category_weights"]
    cases = spec["cases"]

    per_category: dict[str, list[bool]] = {c: [] for c in weights}
    details = []
    for case in cases:
        expected = expected_all[case["id"]]
        actual, error = run_case(case)
        if error is None:
            error = first_difference(expected, actual)
        passed = error is None
        per_category[case["category"]].append(passed)
        details.append(
            {
                "id": case["id"],
                "category": case["category"],
                "passed": passed,
                "error": error,
            }
        )

    reward = 0.0
    summary = {}
    for category, weight in weights.items():
        results = per_category[category]
        rate = sum(results) / len(results) if results else 0.0
        reward += weight * rate
        summary[category] = {
            "passed": sum(results),
            "total": len(results),
            "weight": weight,
        }
    reward = round(min(max(reward, 0.0), 1.0), 6)

    LOGS.mkdir(parents=True, exist_ok=True)
    (LOGS / "reward.txt").write_text(f"{reward}\n")
    (LOGS / "results.json").write_text(
        json.dumps(
            {"reward": reward, "categories": summary, "cases": details},
            indent=1,
            ensure_ascii=False,
        )
        + "\n"
    )

    total_passed = sum(d["passed"] for d in details)
    print(f"passed {total_passed}/{len(details)} cases, reward {reward}")
    for category, s in summary.items():
        print(
            f"  {category:17s} {s['passed']:3d}/{s['total']:3d}  (weight {s['weight']:.2f})"
        )
    for d in details:
        if not d["passed"]:
            print(f"  FAIL {d['id']}: {d['error']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
