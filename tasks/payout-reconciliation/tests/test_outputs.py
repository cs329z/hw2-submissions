"""Verifier for payout-reconciliation.

Two checks, both required for reward 1:
  1. visible: the report the agent wrote at /app/output/report.json equals the expected report for /app/data.
  2. held-out: the agent's /app/reconcile.py, run on 12 days of data it never saw, writes the expected report.
Check 2 is what stops a hand-edited or hardcoded report from passing: the script itself has to follow the runbook.
"""

import json
import subprocess
import sys
from pathlib import Path

TESTS = Path("/tests")
PAYOUT_KEYS = {"payout_id", "computed_cents", "bank_cents", "status"}
ISSUE_KEYS = {"order_id", "issue"}


def load_report(path):
    """Return (report, error). The report must be a JSON object holding the two lists the runbook describes."""
    try:
        report = json.loads(Path(path).read_text())
    except (OSError, ValueError) as e:
        return None, f"cannot read a JSON report at {path}: {e}"
    if not isinstance(report, dict):
        return None, "report is not a JSON object"
    for key, fields in (("payouts", PAYOUT_KEYS), ("order_issues", ISSUE_KEYS)):
        entries = report.get(key)
        if not isinstance(entries, list) or not all(isinstance(e, dict) and set(e) == fields for e in entries):
            return None, f"'{key}' must be a list of objects with exactly the keys {sorted(fields)}"
    return report, None


def compare(report, expected):
    """Return a list of human-readable differences; empty means the report is correct."""
    problems = []
    got = {p["payout_id"]: p for p in report["payouts"]}
    want = {p["payout_id"]: p for p in expected["payouts"]}
    wrong = [pid for pid in want if pid in got and got[pid] != want[pid]]
    missing = [pid for pid in want if pid not in got]
    extra = [pid for pid in got if pid not in want]
    print(f"    payouts: {len(want) - len(wrong) - len(missing)}/{len(want)} correct, "
          f"{len(wrong)} wrong, {len(missing)} missing, {len(extra)} extra")
    for pid in wrong[:3]:
        problems.append(f"payout {pid}: got {got[pid]}, expected {want[pid]}")
    if missing:
        problems.append(f"missing payouts: {missing[:3]}")
    if extra:
        problems.append(f"unexpected payouts: {extra[:3]}")

    got_issues = {(i["order_id"], i["issue"]) for i in report["order_issues"]}
    want_issues = {(i["order_id"], i["issue"]) for i in expected["order_issues"]}
    print(f"    order issues: {len(got_issues & want_issues)}/{len(want_issues)} found, "
          f"{len(got_issues - want_issues)} false alarms")
    if want_issues - got_issues:
        problems.append(f"issues not reported: {sorted(want_issues - got_issues)[:5]}")
    if got_issues - want_issues:
        problems.append(f"issues that should not be reported: {sorted(got_issues - want_issues)[:5]}")
    return problems


def check(name, report_path, expected_path):
    print(f"[{name}]")
    report, error = load_report(report_path)
    problems = [error] if error else compare(report, json.loads(Path(expected_path).read_text()))
    for problem in problems:
        print(f"    FAIL {problem}")
    print(f"    {'PASS' if not problems else 'FAIL'}")
    return not problems


def run_on_held_out(script, data_dir, out):
    out.unlink(missing_ok=True)
    try:
        result = subprocess.run(["python3", str(script), "--data-dir", str(data_dir), "--out", str(out)],
                                capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        print("    reconcile.py timed out on the held-out data")
        return
    if result.returncode != 0:
        print(f"    reconcile.py exited with {result.returncode}: {result.stderr[-500:]}")


def main():
    visible = check("visible data", Path("/app/output/report.json"), TESTS / "expected_visible.json")
    held_out_report = Path("/tmp/held_out_report.json")
    run_on_held_out(Path("/app/reconcile.py"), TESTS / "hidden_data", held_out_report)
    held_out = check("held-out data", held_out_report, TESTS / "expected_hidden.json")
    return 0 if visible and held_out else 1


if __name__ == "__main__":
    sys.exit(main())
