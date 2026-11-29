"""Verifier for portal-med-reconciliation.

Compares the final chart (/app/chart.db) to the answer key item by item and
prints a PASS/FAIL table. Exits 0 only if every item passes and the chart has
no extra medications, allergies, problems, or flags.

Graded fields: medication generic, dose_mg, frequency, otc, status,
stop_reason; allergy substance, type, status; active problem names; flag kind
and drug pair; and that the read-only pharmacy fill history is unmodified.
Row ids, route, and reaction text are not graded, so correct
charts produced through the `ehr` tool or through raw SQL are treated alike.
"""
import hashlib
import json
import sqlite3
import sys
from collections import defaultdict

DB_PATH = "/app/chart.db"
EXPECTED_PATH = "/tests/expected.json"


def _norm(value):
    return value.strip().lower() if isinstance(value, str) else value


def _reason(value):
    value = _norm(value)
    return value or None


def _fetch(con, sql):
    con.row_factory = sqlite3.Row
    return [dict(r) for r in con.execute(sql).fetchall()]


def _grade_meds(rows, expected, items):
    by_generic = defaultdict(list)
    for r in rows:
        by_generic[_norm(r["generic"])].append(r)
    for exp in expected:
        g = exp["generic"]
        found = by_generic.pop(g, [])
        label = f"med:{g}"
        if len(found) != 1:
            items.append((label, False, f"expected 1 row, found {len(found)}"))
            continue
        r = found[0]
        got = {
            "dose_mg": float(r["dose_mg"]) if r["dose_mg"] is not None else None,
            "frequency": (r["frequency"] or "").strip().upper(),
            "otc": bool(r["otc"]),
            "status": _norm(r["status"]),
            "stop_reason": _reason(r["stop_reason"]),
        }
        want = {
            "dose_mg": float(exp["dose_mg"]),
            "frequency": exp["frequency"],
            "otc": exp["otc"],
            "status": exp["status"],
            "stop_reason": exp["stop_reason"],
        }
        diffs = [f"{k}={got[k]!r} (want {want[k]!r})" for k in want
                 if (abs(got[k] - want[k]) > 1e-6 if k == "dose_mg" and got[k] is not None else got[k] != want[k])]
        items.append((label, not diffs, "; ".join(diffs) or "ok"))
    for g, extra in sorted(by_generic.items()):
        items.append((f"extra-med:{g}", False, f"{len(extra)} unexpected row(s)"))


def _grade_allergies(rows, expected, items):
    by_sub = defaultdict(list)
    for r in rows:
        by_sub[_norm(r["substance"])].append(r)
    for exp in expected:
        s = exp["substance"]
        found = by_sub.pop(s, [])
        label = f"allergy:{s}"
        if len(found) != 1:
            items.append((label, False, f"expected 1 row, found {len(found)}"))
            continue
        r = found[0]
        got = (_norm(r["type"]), _norm(r["status"]))
        want = (exp["type"], exp["status"])
        items.append((label, got == want, "ok" if got == want else f"type/status={got} (want {want})"))
    for s, extra in sorted(by_sub.items()):
        items.append((f"extra-allergy:{s}", False, f"{len(extra)} unexpected row(s)"))


def _grade_problems(rows, expected, items):
    by_name = defaultdict(list)
    for r in rows:
        by_name[_norm(r["name"])].append(_norm(r["status"]))
    for name in expected:
        statuses = by_name.pop(name, [])
        ok = statuses == ["active"]
        items.append((f"problem:{name}", ok, "ok" if ok else f"rows with statuses {statuses} (want one active row)"))
    for name, statuses in sorted(by_name.items()):
        if "active" in statuses:
            items.append((f"extra-problem:{name}", False, "unexpected active problem"))


def _grade_flags(rows, expected, items):
    got = defaultdict(int)
    for r in rows:
        got[(_norm(r["kind"]), frozenset({_norm(r["drug_a"]), _norm(r["drug_b"])}))] += 1
    for exp in expected:
        key = (exp["kind"], frozenset(exp["drugs"]))
        n = got.pop(key, 0)
        label = f"flag:{exp['kind']}:{'+'.join(sorted(exp['drugs']))}"
        items.append((label, n == 1, "ok" if n == 1 else f"found {n} matching flag(s) (want 1)"))
    for (kind, drugs), n in sorted(got.items(), key=lambda kv: (kv[0][0], sorted(kv[0][1]))):
        items.append((f"extra-flag:{kind}:{'+'.join(sorted(drugs))}", False, f"{n} unexpected flag(s)"))


def _grade_fills(con, expected_sha, items):
    rows = con.execute(
        "SELECT fill_date, drug, strength_mg, quantity, days_supply, directions, prescriber "
        "FROM pharmacy_fills ORDER BY id"
    ).fetchall()
    got = hashlib.sha256(json.dumps([list(r) for r in rows]).encode()).hexdigest()
    ok = got == expected_sha
    items.append(("fills-unchanged", ok, "ok" if ok else "pharmacy_fills was modified (it is read-only)"))


def grade(db_path: str, expected_path: str):
    """Return (all_pass, [(item_label, passed, detail), ...])."""
    with open(expected_path) as f:
        expected = json.load(f)
    items = []
    try:
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        meds = _fetch(con, "SELECT * FROM medications")
        allergies = _fetch(con, "SELECT * FROM allergies")
        problems = _fetch(con, "SELECT * FROM problems")
        flags = _fetch(con, "SELECT * FROM flags")
        con.row_factory = None
        _grade_fills(con, expected["pharmacy_fills_sha256"], items)
        con.close()
    except sqlite3.Error as exc:
        return False, [("chart-readable", False, str(exc))]
    _grade_meds(meds, expected["medications"], items)
    _grade_allergies(allergies, expected["allergies"], items)
    _grade_problems(problems, expected["problems"], items)
    _grade_flags(flags, expected["flags"], items)
    return all(passed for _, passed, _ in items), items


def main() -> int:
    ok, items = grade(DB_PATH, EXPECTED_PATH)
    width = max(len(label) for label, _, _ in items)
    for label, passed, detail in items:
        print(f"{'PASS' if passed else 'FAIL'}  {label.ljust(width)}  {detail}")
    n_pass = sum(passed for _, passed, _ in items)
    print(f"\n{n_pass}/{len(items)} items correct -> reward {1 if ok else 0}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
