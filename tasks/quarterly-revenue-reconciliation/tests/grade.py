#!/usr/bin/env python3
"""Verifier for quarterly-revenue-reconciliation.

Standard library only: the image's own python runs this, so grading needs no
network and no installed packages. That keeps the result deterministic when the
task is rebuilt from a clean checkout.

The deliverable is a reusable program, so it is graded by RUNNING it on several
exports it has not seen, for several quarters:

    A  2025Q3  the same export the agent developed against
    B  2025Q3  same shape, different numbers
    C  2025Q4  spans the end of daylight saving on 2025-11-02
    D  2025Q2  contains a nine-day gap in the published FX rates
    E  2026Q1  spans the start of daylight saving on 2026-03-08

Held-out data lives under /tests, which is mounted only while the verifier
runs. Instance A is graded from the /tests copy too, not from /app/data: the
agent can write to /app for the whole episode, and grading against data it
could have edited would let a tampered export define its own answer.

Scoring: each instance contributes equally, and within an instance each of the
four keys is scored independently.
  - the three USD figures are accepted within +/- 5.00 of the truth
  - orders_counted must match exactly
"""

from __future__ import annotations

import json
import math
import subprocess
import tempfile
from pathlib import Path

PROGRAM = Path("/app/reconcile.py")
INSTANCES_DIR = Path("/tests/instances")
MANIFEST = Path("/tests/instances.json")
REWARD = Path("/logs/verifier/reward.txt")

MONEY_TOLERANCE = 5.00
MONEY_KEYS = ("net_revenue_usd", "gross_revenue_usd", "refunds_usd")
EXACT_KEYS = ("orders_counted",)
ALL_KEYS = MONEY_KEYS + EXACT_KEYS
RUN_TIMEOUT_SEC = 120

NOTES = {
    "A": "the export the agent developed against",
    "B": "unseen export, same quarter",
    "C": "unseen export, quarter spanning the end of DST",
    "D": "unseen export, nine-day gap in published rates",
    "E": "unseen export, quarter spanning the start of DST",
}


def write_reward(value: float) -> None:
    REWARD.parent.mkdir(parents=True, exist_ok=True)
    REWARD.write_text(f"{value:.4f}\n")
    print(f"\nreward = {value:.4f}")


def as_number(value: object) -> float | None:
    """Accept ints, floats and numeric strings; reject bools, NaN and junk."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
    elif isinstance(value, str):
        try:
            number = float(value.strip().replace(",", "").lstrip("$"))
        except ValueError:
            return None
    else:
        return None
    if math.isnan(number) or math.isinf(number):
        return None
    return number


def run_instance(name: str, quarter: str, expected: dict) -> float:
    """Run the agent's program on one instance; return the fraction of keys correct."""
    data_dir = INSTANCES_DIR / name
    print(f"\n=== instance {name}  quarter {quarter}  ({NOTES.get(name, '')})")

    with tempfile.TemporaryDirectory() as tmp:
        out_path = Path(tmp) / "out.json"
        cmd = [
            "python3", str(PROGRAM),
            "--data", str(data_dir),
            "--quarter", quarter,
            "--out", str(out_path),
        ]
        print("    $ " + " ".join(cmd))
        try:
            proc = subprocess.run(
                cmd, cwd="/app", capture_output=True, text=True, timeout=RUN_TIMEOUT_SEC
            )
        except subprocess.TimeoutExpired:
            print(f"    FAIL did not finish within {RUN_TIMEOUT_SEC}s")
            return 0.0

        if proc.returncode != 0:
            print(f"    FAIL exit status {proc.returncode}")
            tail = (proc.stderr or proc.stdout or "").strip().splitlines()[-12:]
            for line in tail:
                print(f"         {line[:160]}")
            return 0.0

        if not out_path.is_file():
            print("    FAIL exited 0 but wrote nothing to --out")
            return 0.0

        raw = out_path.read_text()
        try:
            answer = json.loads(raw)
        except json.JSONDecodeError as exc:
            print(f"    FAIL --out is not valid JSON: {exc}")
            print(f"         first 300 bytes: {raw[:300]!r}")
            return 0.0

        if not isinstance(answer, dict):
            print(f"    FAIL --out must hold a JSON object, got {type(answer).__name__}")
            return 0.0

    correct = 0
    print(f"    {'key':22s} {'reported':>16s} {'expected':>16s} {'delta':>12s}  verdict")
    for key in ALL_KEYS:
        truth = float(expected[key])
        if key not in answer:
            print(f"    {key:22s} {'<missing>':>16s} {truth:16.2f} {'-':>12s}  FAIL")
            continue
        got = as_number(answer[key])
        if got is None:
            print(f"    {key:22s} {str(answer[key])[:16]:>16s} {truth:16.2f} {'-':>12s}  FAIL not a number")
            continue
        if key in EXACT_KEYS:
            ok = float(got).is_integer() and int(got) == int(truth)
            limit = "exact"
        else:
            ok = abs(got - truth) <= MONEY_TOLERANCE
            limit = f"+/-{MONEY_TOLERANCE:.2f}"
        correct += ok
        print(
            f"    {key:22s} {got:16.2f} {truth:16.2f} {got - truth:+12.2f}  "
            f"{'PASS' if ok else 'FAIL'} ({limit})"
        )

    score = correct / len(ALL_KEYS)
    print(f"    instance {name}: {correct}/{len(ALL_KEYS)} keys correct -> {score:.2f}")
    return score


def main() -> None:
    manifest = json.loads(MANIFEST.read_text())

    if not PROGRAM.is_file():
        print(f"FAIL {PROGRAM} does not exist")
        write_reward(0.0)
        return

    scores = {
        name: run_instance(name, spec["quarter"], spec["expected"])
        for name, spec in sorted(manifest.items())
    }

    print("\n--- summary " + "-" * 58)
    for name, score in scores.items():
        print(f"    instance {name} ({manifest[name]['quarter']}): {score:.2f}")
    write_reward(round(sum(scores.values()) / len(scores), 4))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # never leave the reward unwritten
        print(f"FAIL verifier error: {type(exc).__name__}: {exc}")
        write_reward(0.0)
        raise SystemExit(0)
