"""Run the standard practice scorecard and supplemental restart diagnostics."""

import argparse
from pathlib import Path
import subprocess
import sys

from restart_practice import RESTART_PRACTICE_VARIANTS
from run_suite import _iter_failures, load_suite


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", type=Path)
    args = parser.parse_args()

    runner = Path(__file__).with_name("run_suite.py")
    standard = subprocess.run(
        [sys.executable, str(runner), "--", str(args.suite)], check=False,
    )
    if standard.returncode:
        return standard.returncode

    cases = load_suite(args.suite)
    print("\nSupplemental restart practice (diagnostic only)")
    detected = 0
    for name, variant in RESTART_PRACTICE_VARIANTS.items():
        detail = next(
            (detail for phase, detail in _iter_failures(cases, variant) if phase == "restart"),
            None,
        )
        if detail is None:
            print(f"  RESTART DIAGNOSTIC SURVIVED {name}")
        else:
            detected += 1
            print(f"  RESTART DIAGNOSTIC DETECTED {name} — {detail}")
    print(f"Supplemental restart diagnostics detected: {detected}/{len(RESTART_PRACTICE_VARIANTS)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
