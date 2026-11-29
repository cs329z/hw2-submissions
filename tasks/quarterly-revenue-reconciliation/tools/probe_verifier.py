#!/usr/bin/env python3
"""Score a candidate reconcile.py against every graded instance, on the host.

This is the evidence behind the Fidelity claims in report.pdf: a verifier is
only as good as the wrong answers it rejects, so each deliberately flawed
program below was run through the same scoring rule the container uses.

It reproduces tests/grade.py's scoring without Docker, so a claim like
"hard-coding the visible instance's figures scores 0.20" can be re-derived in
a few seconds rather than taken on trust.

  uv run --no-project python tools/probe_verifier.py              # all probes
  uv run --no-project python tools/probe_verifier.py PROGRAM.py   # just one
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent.parent
INSTANCES = TASK_DIR / "tests" / "instances"
MANIFEST = TASK_DIR / "tests" / "instances.json"
PROBES = TASK_DIR / "tools" / "probes"

MONEY_TOLERANCE = 5.00
MONEY_KEYS = ("net_revenue_usd", "gross_revenue_usd", "refunds_usd")
EXACT_KEYS = ("orders_counted",)
ALL_KEYS = MONEY_KEYS + EXACT_KEYS


def score_instance(program: Path, data_dir: Path, quarter: str, expected: dict) -> float:
    """Fraction of the four keys this program gets right on one instance."""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "out.json"
        try:
            proc = subprocess.run(
                ["python3", str(program), "--data", str(data_dir),
                 "--quarter", quarter, "--out", str(out)],
                capture_output=True, text=True, timeout=120,
            )
        except subprocess.TimeoutExpired:
            return 0.0
        if proc.returncode != 0 or not out.is_file():
            return 0.0
        try:
            answer = json.loads(out.read_text())
        except json.JSONDecodeError:
            return 0.0
    if not isinstance(answer, dict):
        return 0.0

    correct = 0
    for key in ALL_KEYS:
        if key not in answer:
            continue
        try:
            got = float(answer[key])
        except (TypeError, ValueError):
            continue
        truth = float(expected[key])
        if key in EXACT_KEYS:
            correct += got.is_integer() and int(got) == int(truth)
        else:
            correct += abs(got - truth) <= MONEY_TOLERANCE
    return correct / len(ALL_KEYS)


def score_program(program: Path, manifest: dict) -> tuple[float, dict[str, float]]:
    per = {
        name: score_instance(program, INSTANCES / name, spec["quarter"], spec["expected"])
        for name, spec in sorted(manifest.items())
    }
    return sum(per.values()) / len(per), per


def main() -> None:
    manifest = json.loads(MANIFEST.read_text())
    names = sorted(manifest)

    if len(sys.argv) > 1:
        programs = [Path(a) for a in sys.argv[1:]]
    else:
        programs = sorted(PROBES.glob("*.py"))
        if not programs:
            raise SystemExit(f"no probe programs in {PROBES}")

    print(f"{'program':28s} {'reward':>7s}   " + "     ".join(names))
    print("-" * 74)
    for program in programs:
        if not program.is_file():
            print(f"{program.name:28s} {'n/a':>7s}   (file not found)")
            continue
        reward, per = score_program(program, manifest)
        cells = "  ".join(f"{per[n]:.2f}" for n in names)
        print(f"{program.stem:28s} {reward:7.2f}   {cells}")


if __name__ == "__main__":
    main()
