"""Verifier for spreadsheet-engine.

Runs `python /app/sheet.py INPUT OUTPUT` on every hidden sheet in /tests/cases and
compares every cell with the expected value:
  - numbers: relative tolerance 1e-9 (absolute 1e-9 near zero); a boolean is not a number
  - text, booleans and errors ({"error": "#..."}): exact
  - the output must have exactly one entry per input cell
Reward 1 only if every sheet is completely correct (exit code 0), otherwise 0.

Usage: python test_outputs.py [program] [cases_dir]
"""

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

TIMEOUT = 10  # seconds per sheet (stated in instruction.md)


def same(expected, got):
    if isinstance(expected, bool) or isinstance(got, bool):
        return type(expected) is type(got) and expected == got
    if isinstance(expected, (int, float)):
        return isinstance(got, (int, float)) and math.isclose(expected, got, rel_tol=1e-9, abs_tol=1e-9)
    return expected == got


def check_sheet(program, input_path, expected):
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "output.json"
        try:
            result = subprocess.run([sys.executable, str(program), str(input_path), str(out)],
                                    capture_output=True, text=True, timeout=TIMEOUT, cwd=str(Path(program).parent))
        except subprocess.TimeoutExpired:
            return [f"timed out after {TIMEOUT} s"]
        if result.returncode != 0:
            return [f"exit code {result.returncode}: {result.stderr.strip()[-300:]}"]
        try:
            got = json.loads(out.read_text())
        except (OSError, json.JSONDecodeError) as e:
            return [f"no valid JSON output: {e}"]
    if not isinstance(got, dict):
        return ["output is not a JSON object"]
    problems = []
    for name in sorted(set(expected) | set(got)):
        if name not in got:
            problems.append(f"{name}: missing")
        elif name not in expected:
            problems.append(f"{name}: unexpected extra cell")
        elif not same(expected[name], got[name]):
            problems.append(f"{name}: expected {json.dumps(expected[name])}, got {json.dumps(got[name])}")
    return problems


def main():
    program = Path(sys.argv[1] if len(sys.argv) > 1 else "/app/sheet.py").resolve()
    cases = Path(sys.argv[2] if len(sys.argv) > 2 else "/tests/cases").resolve()
    if not program.exists():
        print(f"FAIL: {program} does not exist")
        sys.exit(1)
    inputs = sorted(cases.glob("*.input.json"))
    failed = 0
    for input_path in inputs:
        expected = json.loads(Path(str(input_path).replace(".input.json", ".expected.json")).read_text())
        problems = check_sheet(program, input_path, expected)
        if problems:
            failed += 1
            name = input_path.name.replace(".input.json", "")
            print(f"{name}: {len(problems)} wrong cell(s); e.g. " + "; ".join(problems[:3]))
    print(f"{len(inputs) - failed}/{len(inputs)} sheets completely correct")
    if failed:
        print("FAIL")
        sys.exit(1)
    print("PASS")


if __name__ == "__main__":
    main()
