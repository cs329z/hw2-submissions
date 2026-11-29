"""Verifier for ledger-reconcile.

Runs the agent's pipeline, through its unchanged command-line interface, on
held-out exports in tests/data/ and compares each report with the expected one.
The agent never sees these exports. Each one is built to exercise particular
rules of SPEC.md. The reward is the fraction of exports whose report is
exactly right: every month present, no extra months, and every value correct.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
MONEY_FIELDS = ("gross_usd", "refunds_usd", "disputes_usd", "net_usd")
COUNT_FIELDS = ("charge_count", "refund_count")
ALL_FIELDS = set(MONEY_FIELDS + COUNT_FIELDS)
MONEY_RE = re.compile(r"-?\d+\.\d{2}")
TIMEOUT_SEC = 60
MAX_PROBLEMS_SHOWN = 12


def run_pipeline(app_dir, events, rates):
    """Run `python -m ledger` from app_dir. Return (report, None) or (None, error lines)."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        export, rate_file, output = tmp / "events.jsonl", tmp / "rates.csv", tmp / "report.json"
        shutil.copy(events, export)
        shutil.copy(rates, rate_file)
        command = [
            sys.executable, "-m", "ledger",
            "--events", str(export), "--rates", str(rate_file), "--output", str(output),
        ]
        try:
            proc = subprocess.run(
                command, cwd=app_dir, capture_output=True, text=True, timeout=TIMEOUT_SEC
            )
        except subprocess.TimeoutExpired:
            return None, [f"pipeline did not finish within {TIMEOUT_SEC}s"]
        if proc.returncode != 0:
            tail = (proc.stderr or proc.stdout).strip().splitlines()[-5:]
            return None, [f"pipeline exited with status {proc.returncode}", *tail]
        if not output.is_file():
            return None, ["pipeline exited successfully but did not write --output"]
        try:
            return json.loads(output.read_text()), None
        except json.JSONDecodeError as e:
            return None, [f"output is not valid JSON: {e}"]


def compare(got, expected):
    """Return a list of differences between a report and the expected report."""
    if not isinstance(got, dict):
        return ["output must be a JSON object keyed by month"]
    problems = []
    missing = sorted(set(expected) - set(got))
    extra = sorted(set(got) - set(expected))
    if missing:
        problems.append(f"missing months: {', '.join(missing)}")
    if extra:
        problems.append(f"unexpected months: {', '.join(map(str, extra))}")
    for month in sorted(set(expected) & set(got)):
        row, want = got[month], expected[month]
        if not isinstance(row, dict):
            problems.append(f"{month}: value must be an object")
            continue
        if set(row) != ALL_FIELDS:
            problems.append(f"{month}: keys are {sorted(row)}, expected {sorted(ALL_FIELDS)}")
        for field in MONEY_FIELDS:
            value = row.get(field)
            if not isinstance(value, str) or not MONEY_RE.fullmatch(value):
                problems.append(f"{month}.{field}: {value!r} is not a string with two decimals")
            elif Decimal(value) != Decimal(want[field]):
                problems.append(f"{month}.{field}: got {value}, expected {want[field]}")
        for field in COUNT_FIELDS:
            value = row.get(field)
            if type(value) is not int:
                problems.append(f"{month}.{field}: {value!r} is not an integer")
            elif value != want[field]:
                problems.append(f"{month}.{field}: got {value}, expected {want[field]}")
    return problems


def check_case(app_dir, case_dir, expected_name="expected.json"):
    expected = json.loads((case_dir / expected_name).read_text())
    report, error = run_pipeline(app_dir, case_dir / "events.jsonl", case_dir / "rates.csv")
    return error if error else compare(report, expected)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--app-dir", default=os.environ.get("LEDGER_APP_DIR", "/app"))
    parser.add_argument("--reward-file", default="/logs/verifier/reward.txt")
    args = parser.parse_args()

    reward_file = Path(args.reward_file)
    reward_file.parent.mkdir(parents=True, exist_ok=True)
    reward_file.write_text("0\n")  # until every case has been checked

    cases = sorted(p for p in DATA_DIR.iterdir() if p.is_dir())
    passed = 0
    for case in cases:
        problems = check_case(Path(args.app_dir), case)
        print(f"[{'PASS' if not problems else 'FAIL'}] {case.name}")
        for line in problems[:MAX_PROBLEMS_SHOWN]:
            print(f"    {line}")
        if len(problems) > MAX_PROBLEMS_SHOWN:
            print(f"    ... and {len(problems) - MAX_PROBLEMS_SHOWN} more")
        passed += not problems

    reward = passed / len(cases)
    print(f"\n{passed}/{len(cases)} held-out exports match the spec; reward = {reward:.4f}")
    reward_file.write_text(f"{reward}\n")


if __name__ == "__main__":
    main()
