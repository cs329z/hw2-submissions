#!/usr/bin/env python3
"""Runs each public example through runner.js and compares it with the output recorded from
the real Swift SDK, using the same comparison rules as the hidden grader.

    python3 /app/check_examples.py
"""

import json
import subprocess
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent


def same(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    return type(a) is type(b) and a == b


failed = 0
for case in sorted((APP / "examples").glob("*.json")):
    if case.name.endswith(".expected.json"):
        continue
    expected = json.loads(case.with_name(case.stem + ".expected.json").read_text())
    proc = subprocess.run(["node", str(APP / "runner.js")], stdin=case.open(), capture_output=True, text=True)
    if proc.returncode != 0:
        print(f"FAIL {case.name}: runner exited {proc.returncode}\n{proc.stderr[-2000:]}")
        failed += 1
        continue
    actual = json.loads(proc.stdout)
    if same(expected, actual):
        print(f"PASS {case.name}")
    else:
        print(f"FAIL {case.name}: output differs from {case.stem}.expected.json")
        failed += 1
sys.exit(1 if failed else 0)
