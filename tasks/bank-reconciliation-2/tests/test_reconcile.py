"""Verifier for the bank-reconciliation task.

Runs the agent's /app/reconcile.py on clean copies of October and of November (which
the agent never saw) and compares each reconciliation.json with the answer key. Prints
one PASS/FAIL line per check and exits 0 only if every check passes in both months.
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path("/app/reconcile.py")
TESTS = Path(__file__).parent
MONTHS = ["2026-10", "2026-11"]
AMOUNT_KEYS = ["bank_closing_balance", "book_closing_balance", "card_fees",
               "adjusted_bank_balance", "adjusted_book_balance", "difference"]
LIST_KEYS = ["deposits_in_transit", "outstanding_checks", "stale_checks",
             "unrecorded_bank_items", "duplicate_ledger_entries"]


def run_script(month, workdir):
    """Run the script on a fresh copy of the month's input files; return its JSON or None."""
    folder = workdir / month
    shutil.copytree(TESTS / "data" / month, folder)
    try:
        proc = subprocess.run([sys.executable, str(SCRIPT), str(folder)], cwd="/app",
                              capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        print(f"[FAIL] {month}: script did not finish within 120 seconds")
        return None
    output = folder / "reconciliation.json"
    if proc.returncode != 0 or not output.is_file():
        print(f"[FAIL] {month}: script exited with code {proc.returncode} and wrote "
              f"{'a' if output.is_file() else 'no'} reconciliation.json\n{proc.stderr[-2000:]}")
        return None
    try:
        return json.loads(output.read_text())
    except json.JSONDecodeError as error:
        print(f"[FAIL] {month}: reconciliation.json is not valid JSON ({error})")
        return None


def pairs(value):
    """amount_mismatches as a sorted list of (entry_id, txn_id), or None if malformed."""
    if not isinstance(value, list) or not all(isinstance(m, dict) for m in value):
        return None
    return sorted((m.get("entry_id"), m.get("txn_id")) for m in value)


def compare(month, got, expected):
    """Print one line per check; return True if all of them pass."""
    results = []

    def check(name, passed, detail):
        results.append(passed)
        print(f"[{'PASS' if passed else 'FAIL'}] {month} {name}" + ("" if passed else f": {detail}"))

    check("month", got.get("month") == expected["month"], f"got {got.get('month')!r}")
    for key in AMOUNT_KEYS:
        value = got.get(key)
        is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
        check(key, is_number and abs(value - expected[key]) < 0.005,
              f"got {value!r}, expected {expected[key]}")
    for key in LIST_KEYS:
        value = got.get(key)
        check(key, isinstance(value, list) and sorted(map(str, value)) == sorted(expected[key]),
              f"got {value!r}, expected {expected[key]}")
    check("amount_mismatches", pairs(got.get("amount_mismatches")) == pairs(expected["amount_mismatches"]),
          f"got {got.get('amount_mismatches')!r}, expected {expected['amount_mismatches']}")
    return all(results)


def main():
    if not SCRIPT.is_file():
        print(f"[FAIL] {SCRIPT} does not exist")
        sys.exit(1)
    # Load the answer keys, then delete them, so the script under test cannot read them.
    answers = {m: json.loads((TESTS / "expected" / f"{m}.json").read_text()) for m in MONTHS}
    shutil.rmtree(TESTS / "expected")
    all_passed = True
    with tempfile.TemporaryDirectory() as tmp:
        for month in MONTHS:
            expected = answers[month]
            got = run_script(month, Path(tmp))
            passed = got is not None and compare(month, got, expected)
            all_passed = all_passed and passed
    print("ALL CHECKS PASSED" if all_passed else "SOME CHECKS FAILED")
    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    main()
