#!/usr/bin/env python3
"""Verifier for the cash-reconciliation task.

Checks, all of which must pass for reward 1 (otherwise 0):
  1. /app/output/2026-10.json (the October deliverable) equals the true October reconciliation.
  2. /app/reconcile.py, run on PRISTINE copies of five months of inputs -- July and October
     (visible to the agent) and three hidden months -- produces the true reconciliation for each.

Comparison is semantic: list order, ID order within a match, JSON key order and extra keys
do not matter; amounts may be strings or numbers and are compared exactly to the cent.

Ground truth (tests/data/expected/*.json) comes from the data generator's simulation, not from
the reference solution.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path

TESTS = Path(__file__).resolve().parent
INPUTS = TESTS / "data" / "inputs"
EXPECTED = TESTS / "data" / "expected"
PROGRAM = Path("/app/reconcile.py")
DELIVERABLE = Path("/app/output/2026-10.json")
MONTHS = ["2026-07", "2026-10", "2026-03", "2026-12", "2027-01", "2027-02"]
TIMEOUT = 120
CENT = Decimal("0.01")

BALANCE_FIELDS = ["bank_closing_balance", "book_closing_balance",
                  "adjusted_bank_balance", "adjusted_book_balance", "difference"]


class Mismatch(Exception):
    pass


def money(v, where: str) -> Decimal:
    if isinstance(v, bool) or not isinstance(v, (str, int, float)):
        raise Mismatch(f"{where}: amount {v!r} is not a string or number")
    try:
        d = Decimal(str(v).strip())
    except InvalidOperation:
        raise Mismatch(f"{where}: amount {v!r} is not a decimal number")
    return d.quantize(CENT) if d == d.quantize(CENT) else d


def field(obj: dict, key: str, where: str):
    if not isinstance(obj, dict) or key not in obj:
        raise Mismatch(f"{where}: missing key {key!r}")
    return obj[key]


def normalize(rec, where: str) -> dict:
    if not isinstance(rec, dict):
        raise Mismatch(f"{where}: output is not a JSON object")
    n = {"period": str(field(rec, "period", where))}
    for k in BALANCE_FIELDS:
        n[k] = money(field(rec, k, where), f"{where}.{k}")

    def lst(key):
        v = field(rec, key, where)
        if not isinstance(v, list):
            raise Mismatch(f"{where}.{key}: not a list")
        return v

    try:
        n["matches"] = Counter(
            (frozenset(field(x, "bank_txn_ids", f"{where}.matches")),
             frozenset(field(x, "ledger_entry_ids", f"{where}.matches")))
            for x in lst("matches"))
        n["exceptions"] = Counter(
            (field(x, "bank_txn_id", f"{where}.exceptions"),
             field(x, "ledger_entry_id", f"{where}.exceptions"),
             money(field(x, "bank_amount", f"{where}.exceptions"), f"{where}.exceptions"),
             money(field(x, "ledger_amount", f"{where}.exceptions"), f"{where}.exceptions"))
            for x in lst("exceptions"))
        n["bank_only"] = Counter(
            (field(x, "bank_txn_id", f"{where}.bank_only"),
             field(x, "category", f"{where}.bank_only"),
             money(field(x, "amount", f"{where}.bank_only"), f"{where}.bank_only"))
            for x in lst("bank_only"))
        n["deposits_in_transit"] = Counter(lst("deposits_in_transit"))
        n["outstanding_payments"] = Counter(lst("outstanding_payments"))
    except TypeError as exc:  # unhashable element, e.g. a dict where an ID was expected
        raise Mismatch(f"{where}: malformed list element ({exc})")
    return n


def describe(diff: Counter) -> str:
    items = [repr(tuple(sorted(x)) if isinstance(x, frozenset) else x) for x in list(diff)[:4]]
    more = "" if len(diff) <= 4 else f" (+{len(diff) - 4} more)"
    return ", ".join(items) + more


def compare(actual: dict, expected: dict, where: str) -> list[str]:
    problems = []
    a = normalize(actual, where)
    e = normalize(expected, f"{where}[expected]")
    for k in ["period"] + BALANCE_FIELDS:
        if a[k] != e[k]:
            problems.append(f"{where}.{k}: got {a[k]}, expected {e[k]}")
    for k in ["matches", "exceptions", "bank_only", "deposits_in_transit", "outstanding_payments"]:
        if a[k] != e[k]:
            extra, missing = a[k] - e[k], e[k] - a[k]
            msg = f"{where}.{k}: {sum(missing.values())} missing, {sum(extra.values())} unexpected"
            if missing:
                msg += f"; e.g. missing {describe(missing)}"
            if extra:
                msg += f"; e.g. unexpected {describe(extra)}"
            problems.append(msg)
    return problems


def load_expected(period: str) -> dict:
    return json.loads((EXPECTED / f"{period}.json").read_text())


def check_deliverable() -> list[str]:
    if not DELIVERABLE.is_file():
        return [f"{DELIVERABLE} does not exist"]
    try:
        actual = json.loads(DELIVERABLE.read_text())
    except (ValueError, UnicodeDecodeError) as exc:
        return [f"{DELIVERABLE} is not valid JSON: {exc}"]
    try:
        return compare(actual, load_expected("2026-10"), "deliverable[2026-10]")
    except Mismatch as exc:
        return [str(exc)]


def check_program(period: str, work: Path) -> list[str]:
    where = f"program[{period}]"
    month_dir = work / "months" / period
    shutil.copytree(INPUTS / period, month_dir)
    out = work / "out" / f"{period}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        proc = subprocess.run([sys.executable, str(PROGRAM), str(month_dir), str(out)],
                              cwd=str(work), capture_output=True, text=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return [f"{where}: timed out after {TIMEOUT}s"]
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout).strip().splitlines()[-3:]
        return [f"{where}: exited with status {proc.returncode}: {' | '.join(tail)}"]
    if not out.is_file():
        return [f"{where}: no output file was written"]
    try:
        actual = json.loads(out.read_text())
    except (ValueError, UnicodeDecodeError) as exc:
        return [f"{where}: output is not valid JSON: {exc}"]
    try:
        return compare(actual, load_expected(period), where)
    except Mismatch as exc:
        return [str(exc)]


def main() -> int:
    results: dict[str, list[str]] = {"deliverable[2026-10]": check_deliverable()}
    if not PROGRAM.is_file():
        for p in MONTHS:
            results[f"program[{p}]"] = [f"{PROGRAM} does not exist"]
    else:
        with tempfile.TemporaryDirectory(prefix="recon-verify-") as tmp:
            for p in MONTHS:
                results[f"program[{p}]"] = check_program(p, Path(tmp))

    passed = 0
    for name, problems in results.items():
        status = "PASS" if not problems else "FAIL"
        passed += not problems
        print(f"[{status}] {name}")
        for msg in problems:
            print(f"        - {msg}")
    total = len(results)
    print(f"\n{passed}/{total} checks passed")
    summary = {"checks_passed": passed, "checks_total": total,
               "results": {k: (not v) for k, v in results.items()}}
    logs = Path("/logs/verifier")
    if logs.is_dir():
        (logs / "details.json").write_text(json.dumps(summary, indent=2) + "\n")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
