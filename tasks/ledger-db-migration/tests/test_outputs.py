#!/usr/bin/env python3
"""Verifier for ledger-db-migration.

For each case below, generate a fresh v1 database, run the reference migration
and the agent's /app/migrate.py on it, and require every v2 table to match the
reference exactly (as a multiset of rows). The "snapshot" case uses the same seed
as /app/data/ledgerly_v1.db; the other cases use seeds the agent never saw and
also contain the situations the snapshot lacks (generate_v1.py --rare), all of
which MIGRATION.md specifies. The "production-scale" case is ~100x the snapshot
and must also finish within MIGRATION.md's 60-second limit.

Reward is 1 only if every case passes; otherwise 0. Per-table, per-column
diagnostics are printed and written to <log dir>/details.json.

Paths can be overridden with env vars for local development (APP_DIR,
TESTS_DIR, VERIFIER_LOG_DIR, AGENT_SCRIPT, VERIFIER_CASES to run a subset).
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

APP_DIR = Path(os.environ.get("APP_DIR", "/app"))
TESTS_DIR = Path(os.environ.get("TESTS_DIR", "/tests"))
LOG_DIR = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
AGENT_SCRIPT = Path(os.environ.get("AGENT_SCRIPT", APP_DIR / "migrate.py"))
WORK = Path(os.environ.get("VERIFIER_WORK_DIR", "/tmp/ledger-verify"))
PYTHON = os.environ.get("VERIFIER_PYTHON", "python3")

CASES = [  # (name, seed, base customers, rare situations, time limit for migrate.py in seconds)
    ("snapshot", 1, 300, False, 180),
    ("fresh-a", 7, 360, True, 180),
    ("fresh-b", 23, 240, True, 180),
    # MIGRATION.md "Performance": production size (~100x the snapshot) within 60 seconds.
    ("production-scale", 101, 30000, True, 60),
]
if os.environ.get("VERIFIER_CASES"):  # local development only
    CASES = [c for c in CASES if c[0] in os.environ["VERIFIER_CASES"].split(",")]

TABLES = {  # table -> (columns, key columns used for diagnostics)
    "customers": (["id", "name", "email", "timezone", "status", "created_at"], ["id"]),
    "invoices": (["id", "customer_id", "number", "currency", "issued_on", "due_on", "status",
                  "subtotal_minor", "tax_minor", "total_minor", "credited_minor", "paid_minor",
                  "total_usd_minor"], ["id"]),
    "invoice_lines": (["id", "invoice_id", "description", "amount_minor", "tax_rate_bp"], ["id"]),
    "payments": (["id", "customer_id", "invoice_id", "currency", "amount_minor", "refunded_minor",
                  "received_at", "method"], ["id"]),
    "refunds": (["id", "payment_id", "amount_minor", "refunded_at"], ["id"]),
    "credit_notes": (["id", "invoice_id", "customer_id", "currency", "amount_minor", "issued_on"], ["id"]),
    "payment_allocations": (["payment_id", "invoice_id", "amount_minor"], ["payment_id", "invoice_id"]),
    "customer_credits": (["customer_id", "currency", "amount_minor"], ["customer_id", "currency"]),
    "migration_issues": (["entity", "entity_id", "code"], ["entity", "entity_id", "code"]),
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_table(db: Path, table: str, columns: list[str]) -> list[tuple]:
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        return [tuple(r) for r in con.execute(f"SELECT {', '.join(columns)} FROM {table}")]
    finally:
        con.close()


def compare_table(expected_db: Path, actual_db: Path, table: str) -> dict:
    columns, key = TABLES[table]
    expected = read_table(expected_db, table, columns)
    try:
        actual = read_table(actual_db, table, columns)
    except sqlite3.Error as exc:
        return {"ok": False, "error": f"cannot read {table}: {exc}", "expected_rows": len(expected)}

    exp_c, act_c = Counter(expected), Counter(actual)
    missing = exp_c - act_c
    extra = act_c - exp_c
    result = {
        "ok": not missing and not extra,
        "expected_rows": len(expected),
        "actual_rows": len(actual),
        "matching_rows": sum((exp_c & act_c).values()),
    }
    if result["ok"]:
        return result

    # Diagnostics: which keys are missing/extra, and which columns differ on shared keys.
    kidx = [columns.index(k) for k in key]
    exp_by_key = {tuple(r[i] for i in kidx): r for r in expected}
    act_by_key = {tuple(r[i] for i in kidx): r for r in actual}
    shared = exp_by_key.keys() & act_by_key.keys()
    column_diffs: Counter = Counter()
    examples = []
    for k in sorted(shared, key=repr):
        e, a = exp_by_key[k], act_by_key[k]
        if e != a:
            for col, ev, av in zip(columns, e, a):
                if ev != av:
                    column_diffs[col] += 1
                    if len(examples) < 8:
                        examples.append({"key": list(k), "column": col, "expected": ev, "actual": av})
    only_expected = sorted(exp_by_key.keys() - act_by_key.keys(), key=repr)
    only_actual = sorted(act_by_key.keys() - exp_by_key.keys(), key=repr)
    result.update({
        "keys_missing": len(only_expected),
        "keys_unexpected": len(only_actual),
        "keys_missing_examples": [list(k) for k in only_expected[:8]],
        "keys_unexpected_examples": [list(k) for k in only_actual[:8]],
        "column_mismatches": dict(column_diffs),
        "mismatch_examples": examples,
    })
    return result


def run_case(name: str, seed: int, n_customers: int, rare: bool, time_limit: int) -> dict:
    case_dir = WORK / name
    shutil.rmtree(case_dir, ignore_errors=True)
    case_dir.mkdir(parents=True)
    src = case_dir / "v1.db"
    expected = case_dir / "expected_v2.db"
    actual = case_dir / "actual_v2.db"

    subprocess.run([PYTHON, str(TESTS_DIR / "generate_v1.py"), str(src), "--seed", str(seed),
                    "--customers", str(n_customers)] + (["--rare"] if rare else []), check=True)
    before = sha256(src)
    subprocess.run([PYTHON, str(TESTS_DIR / "reference_migrate.py"), str(src), str(expected)], check=True)
    assert sha256(src) == before, "reference migration modified its input"

    report: dict = {"seed": seed, "ok": False, "time_limit_sec": time_limit}
    if not AGENT_SCRIPT.is_file():
        report["error"] = f"{AGENT_SCRIPT} does not exist"
        return report
    started = time.monotonic()
    try:
        proc = subprocess.run([PYTHON, str(AGENT_SCRIPT), str(src), str(actual)], cwd=str(APP_DIR),
                              capture_output=True, text=True, timeout=time_limit)
    except subprocess.TimeoutExpired:
        report["error"] = f"migrate.py did not finish within the {time_limit}s limit"
        return report
    report["seconds"] = round(time.monotonic() - started, 2)
    report["exit_code"] = proc.returncode
    if proc.returncode != 0:
        report["error"] = "migrate.py exited non-zero"
        report["stderr_tail"] = proc.stderr[-2000:]
        return report
    if sha256(src) != before:
        report["error"] = "migrate.py modified the v1 database"
        return report
    if not actual.is_file():
        report["error"] = "migrate.py did not create the v2 database"
        return report

    tables = {t: compare_table(expected, actual, t) for t in TABLES}
    report["tables"] = tables
    report["ok"] = all(t["ok"] for t in tables.values())
    return report


def main() -> int:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    results = {name: run_case(name, seed, n, rare, limit) for name, seed, n, rare, limit in CASES}
    passed = all(r["ok"] for r in results.values())

    for name, r in results.items():
        timing = f", migrate.py took {r['seconds']}s of {r['time_limit_sec']}s" if "seconds" in r else ""
        print(f"== case {name} (seed {r['seed']}{timing}): {'PASS' if r['ok'] else 'FAIL'}")
        if "error" in r:
            print(f"   error: {r['error']}")
            if r.get("stderr_tail"):
                print("   stderr (tail):\n" + "\n".join("     " + l for l in r["stderr_tail"].splitlines()[-15:]))
        for table, t in r.get("tables", {}).items():
            status = "ok" if t["ok"] else "MISMATCH"
            print(f"   {table:<17} {status:<9} expected={t['expected_rows']} "
                  f"actual={t.get('actual_rows', '-')} matching={t.get('matching_rows', '-')}")
            if not t["ok"]:
                if "error" in t:
                    print(f"      {t['error']}")
                if t.get("column_mismatches"):
                    print(f"      differing columns: {t['column_mismatches']}")
                for ex in t.get("mismatch_examples", [])[:4]:
                    print(f"      e.g. key={ex['key']} {ex['column']}: expected {ex['expected']!r}, got {ex['actual']!r}")
                if t.get("keys_missing"):
                    print(f"      {t['keys_missing']} expected rows missing, e.g. {t['keys_missing_examples'][:4]}")
                if t.get("keys_unexpected"):
                    print(f"      {t['keys_unexpected']} unexpected rows, e.g. {t['keys_unexpected_examples'][:4]}")

    (LOG_DIR / "details.json").write_text(json.dumps(results, indent=2, default=str))
    print(f"\nRESULT: {'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
