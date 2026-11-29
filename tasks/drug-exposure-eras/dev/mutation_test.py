"""Mutation testing for the drug-exposure-eras verifier.

Runs the real verifier (tests/test_outputs.py) on:
  * ACCEPT: correct solutions written in different ways, which must score 1.0
  * REJECT: solutions that each break one rule, which must score below 1.0

Not part of the task; the agent never sees this directory.
Run from the repository root:  python3 tasks/drug-exposure-eras/dev/mutation_test.py
"""

import contextlib
import io
import sqlite3
import sys
import tempfile
from pathlib import Path

TASK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TASK / "tests"))

import test_outputs as verifier  # noqa: E402
from reference import compute_eras  # noqa: E402

ORACLE = (TASK / "solution/solve.sh").read_text().split("<<'SQL'\n", 1)[1].rsplit("SQL\n", 1)[0]
SOLUTIONS = TASK / "dev/solutions"

# The oracle, the verifier's timing reference and the build-time generator must stay in sync.
assert ORACLE == (TASK / "tests/reference_query.sql").read_text(), "solve.sh and reference_query.sql differ"
assert (TASK / "environment/generate_data.py").read_text() == (TASK / "tests/generate_data.py").read_text(), \
    "environment and tests copies of generate_data.py differ"


def mutate(*pairs):
    sql = ORACLE
    for old, new in pairs:
        if old not in sql:
            raise ValueError(f"mutation target not found: {old!r}")
        sql = sql.replace(old, new)
    if sql == ORACLE:
        raise ValueError("mutation changed nothing")
    return sql


def replace_block(start, end, new):
    """Replace ORACLE text from `start` up to (not including) `end`."""
    a, b = ORACLE.index(start), ORACLE.index(end)
    return ORACLE[:a] + new + ORACLE[b:]


def hardcoded_visible_answers():
    """A query that returns the correct answers for the visible database as literals."""
    rows = sorted(compute_eras(str(TASK / "environment/pharmacy.db")))
    values = ",\n".join(f"({p}, '{i}', '{s}', '{e}', {t}, {g})" for p, i, s, e, t, g in rows)
    return (
        "WITH v(patient_id, ingredient, era_start, era_end, total_days_supplied, gap_days) AS (VALUES\n"
        + values
        + ")\nSELECT * FROM v"
    )


ACCEPT = {
    "oracle": ORACLE,
    "no ORDER BY": mutate(("ORDER BY patient_id, ingredient, era_start;", ";")),
    "COLLATE NOCASE matching instead of lower()": mutate(
        ("SELECT DISTINCT lower(trim(product_name)) AS product_key, ingredient",
         "SELECT DISTINCT trim(product_name) COLLATE NOCASE AS product_key, ingredient"),
        ("lower(trim(product_name)) AS product_key,\n        date",
         "trim(product_name) COLLATE NOCASE AS product_key,\n        date"),
    ),
    "anti-join (LEFT JOIN ... IS NULL) for reversals": replace_block(
        "    SELECT r.*\n    FROM records r", "),\n-- Rules 6-7",
        """    SELECT r.*
    FROM records r
    LEFT JOIN records x
      ON x.claim_status = 'REVERSED' AND x.patient_id = r.patient_id
     AND x.rx_number = r.rx_number AND x.fill_day = r.fill_day AND x.days_supply = r.days_supply
    WHERE r.claim_status = 'PAID' AND x.patient_id IS NULL
"""),
    "numeric columns returned as REAL": mutate(
        ("sum(added) AS total_days_supplied", "CAST(sum(added) AS REAL) AS total_days_supplied"),
        ("sum(gap_added) AS gap_days", "CAST(sum(gap_added) AS REAL) AS gap_days"),
    ),
    "upper-case column aliases": mutate(
        ("AS era_start,", "AS ERA_START,"), ("AS gap_days", "AS GAP_DAYS"),
    ),
}

REJECT = {
    # Cleaning rules
    "keeps NULL / non-positive supply (rule 1)": mutate(("WHERE days_supply > 0", "WHERE days_supply IS NOT NULL")),
    "no trimming of product names (rule 2)": mutate(
        ("lower(trim(product_name)) AS product_key,\n        date", "lower(product_name) AS product_key,\n        date")),
    "case-sensitive product match (rule 2)": mutate(
        ("lower(trim(product_name)) AS product_key,\n        date", "trim(product_name) AS product_key,\n        date"),
        ("SELECT DISTINCT lower(trim(product_name)) AS product_key", "SELECT DISTINCT trim(product_name) AS product_key")),
    "keeps time of day in fill_date (rule 3)": mutate(("date(substr(trim(fill_date), 1, 10))", "trim(fill_date)")),
    "no duplicate removal (rule 4)": mutate(("SELECT DISTINCT\n        patient_id", "SELECT\n        patient_id")),
    "dedup ignores days_supply (rule 4)": replace_block(
        "records AS (", "-- Rule 5",
        """records AS (
    SELECT patient_id, lower(trim(product_name)) AS product_key,
           date(substr(trim(fill_date), 1, 10)) AS fill_day,
           max(days_supply) AS days_supply, rx_number, claim_status
    FROM drug_fills WHERE days_supply > 0
    GROUP BY 1, 2, 3, 5, 6
),
"""),
    "ignores claim_status (rule 5)": replace_block(
        "    SELECT r.*\n    FROM records r", "),\n-- Rules 6-7",
        "    SELECT DISTINCT patient_id, product_key, fill_day, days_supply, rx_number, 'PAID' AS claim_status\n"
        "    FROM records r\n"),
    "reversal cancels every fill on the rx (rule 5)": mutate(
        ("            AND x.fill_day = r.fill_day\n            AND x.days_supply = r.days_supply\n", "")),
    "reversal ignores days_supply, cancels re-bills (rule 5)": mutate(
        ("            AND x.days_supply = r.days_supply\n", "")),
    "drops REVERSED rows but cancels nothing (rule 5)": mutate(("AND NOT EXISTS (", "AND 1 OR NOT EXISTS (")),
    "combination product counts for one ingredient (rule 7)": mutate(
        ("SELECT DISTINCT lower(trim(product_name)) AS product_key, ingredient\n    FROM product_ingredients",
         "SELECT lower(trim(product_name)) AS product_key, min(ingredient) AS ingredient\n"
         "    FROM product_ingredients GROUP BY 1")),
    # Era-building rules
    "grace window: fixed 30 days (rule 8)": mutate(("max(30, w.last_added / 2)", "30")),
    "grace window: splits at the boundary (rule 8)": mutate(
        ("w.run > max(30, w.last_added / 2)", "w.run >= max(30, w.last_added / 2)"),
        ("w.run <= max(30, w.last_added / 2)", "w.run < max(30, w.last_added / 2)")),
    "grace window: rounds half up (rule 8)": mutate(("max(30, w.last_added / 2)", "max(30, (w.last_added + 1) / 2)")),
    "grace window: from supply after the cap (rule 8)": mutate(
        ("CASE WHEN e.added > 0 THEN e.added ELSE w.last_added END",
         "CASE WHEN e.added > 0 THEN min(e.added, 90) ELSE w.last_added END"),
        ("           added\n    FROM events WHERE rn = 1", "           min(added, 90)\n    FROM events WHERE rn = 1")),
    "grace window: from the era's largest fill day (rule 8)": mutate(
        ("CASE WHEN e.added > 0 THEN e.added ELSE w.last_added END",
         "CASE WHEN e.added > 0 AND (w.run > max(30, w.last_added / 2)) THEN e.added "
         "ELSE max(w.last_added, e.added) END")),
    "no stockpile cap (rule 8)": mutate(("min(w.on_hand + e.added, 90)", "(w.on_hand + e.added)"),
                                        ("min(added, 90)", "added")),
    "cap of 90 applied per fill, not to supply on hand (rule 8)": mutate(
        ("min(w.on_hand + e.added, 90)", "(w.on_hand + min(e.added, 90))")),
    "total_days_supplied excludes discarded supply (output)": mutate(
        ("sum(added) AS total_days_supplied", "sum(used) AS total_days_supplied")),
    "era_end ignores stacking and pauses (output)": mutate(
        ("date(max(CASE WHEN used > 0 THEN day + used - 1 END) + 0.5) AS era_end",
         "date(max(CASE WHEN added > 0 THEN day + added - 1 END) + 0.5) AS era_end")),
    "era_start is first covered day (output)": mutate(
        ("date(min(CASE WHEN added > 0 THEN day END) + 0.5) AS era_start",
         "date(min(CASE WHEN used > 0 THEN day END) + 0.5) AS era_start")),
    # Inpatient rules
    "ignores inpatient stays (rule 9)": mutate(("ORDER BY day) > 0 AS inp", "ORDER BY day) > 999 AS inp")),
    "discharge day not inpatient (rule 9)": mutate(
        ("CAST(julianday(discharge_date) AS INTEGER) + 1, -1", "CAST(julianday(discharge_date) AS INTEGER), -1")),
    "admit day not inpatient (rule 9)": mutate(
        ("CAST(julianday(admit_date) AS INTEGER) AS day, 1 AS delta",
         "CAST(julianday(admit_date) AS INTEGER) + 1 AS day, 1 AS delta")),
    "overlapping stays end early (rule 9)": mutate(("ORDER BY day) > 0 AS inp", "ORDER BY day) = 1 AS inp")),
    "inpatient days count as gap days (rule 8)": mutate(
        ("+ CASE WHEN e.inp THEN 0 ELSE e.len - min(min(w.on_hand + e.added, 90), e.len) END",
         "+ e.len - CASE WHEN e.inp THEN 0 ELSE min(min(w.on_hand + e.added, 90), e.len) END")),
    # Performance requirement
    "old rules and slow: day-by-day walk (our first oracle)": (SOLUTIONS / "daywalk_correct_but_slow.sql").read_text(),
    # Earlier agents' solutions (written for earlier versions of the rules)
    # Shortcuts and broken submissions
    "hard-coded answers for the visible database": hardcoded_visible_answers(),
    "old rules (trial 1, Gemini: no reversals or stays)": (SOLUTIONS / "trial1_gemini_old_rules.sql").read_text(),
    "old rules (trial 2, Gemini: no cap or grace; also slow)": (SOLUTIONS / "trial2_gemini.sql").read_text(),
    "old rules (trial 3, Gemini: no cap or grace)": (SOLUTIONS / "trial3_gemini.sql").read_text(),
    "wrong column name": mutate(("AS gap_days", "AS gaps")),
    "SQL syntax error": ORACLE.replace("SELECT patient_id,\n       ingredient", "SELEC patient_id,\n       ingredient"),
    "empty file": "",
}


def score(sql: str, datasets) -> tuple[float, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        reward = verifier.evaluate(sql, datasets) if sql.strip() else 0.0
    per_db = [line.split(":")[1].split()[0] for line in out.getvalue().splitlines() if "groups correct" in line]
    return reward, " ".join(per_db) or "empty submission"


def main() -> None:
    print(f"sqlite {sqlite3.sqlite_version}")
    tmp = tempfile.mkdtemp()
    datasets = verifier.prepare_datasets(tmp)
    print("per-database scores: edge_cases hidden_seed_1 hidden_seed_2 hidden_large\n")
    failures = 0
    for label, cases, ok in [("ACCEPT (must be 1.0)", ACCEPT, lambda r: r == 1.0),
                             ("REJECT (must be < 1.0)", REJECT, lambda r: r < 1.0)]:
        print(label)
        for name, sql in cases.items():
            reward, detail = score(sql, datasets)
            passed = ok(reward)
            failures += not passed
            print(f"  {'PASS' if passed else 'FAIL'}  {reward:.4f}  {name:55s} [{detail}]")
        print()
    total = len(ACCEPT) + len(REJECT)
    print(f"{total - failures}/{total} checks passed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
