"""Verifier for health-claims-queue.

Compares the final state of /app/claims.db with tests/expected.json, the
decisions produced by applying plan_policy.md to the starting database.

Grading is per claim line. Graded lines are every pending line, every line of a claim
that a corrected claim replaces (to be voided), and every history line the manual
requires to be re-adjudicated. A graded line counts as correct only if all of these match:
  - status (approved / denied / void)
  - denial reason (for denials)
  - deductible, copay, coinsurance and plan-pays amounts, to the cent
  - the original fields (member, provider, dates, claim type, replaced claim, service
    code, modifier, billed amount) are unchanged

History lines the manual says to leave alone must stay exactly as they were; each one
that changed adds one incorrect line to the denominator.

Reward = correct graded lines / (graded lines + changed untouched history lines),
written to /logs/verifier/reward.txt.
A per-claim breakdown is written to /logs/verifier/details.json.
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

# Paths can be overridden for local verifier testing (dev/check_verifier.py).
DB = Path(os.environ.get("CLAIMS_DB", "/app/claims.db"))
EXPECTED = Path(__file__).with_name("expected.json")
LOG_DIR = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
AMOUNTS = ["deductible", "copay", "coinsurance", "plan_pays"]


def cents(value) -> int | None:
    try:
        return int((Decimal(str(value)) * 100).to_integral_value())
    except (InvalidOperation, TypeError, ValueError):
        return None


def check_claim(row, exp: dict) -> list[str]:
    if row is None:
        return ["claim line is missing from the database"]
    problems = []
    for field, value in exp["claim"].items():
        if (None if row[field] is None else str(row[field])) != (None if value is None else str(value)):
            problems.append(f"original field {field} was changed ({value} -> {row[field]})")
    want = exp["decision"]
    if row["status"] != want["status"]:
        problems.append(f"status {row['status']} (expected {want['status']})")
        return problems
    if want["status"] == "denied" and row["denial_reason"] != want["denial_reason"]:
        problems.append(f"denial reason {row['denial_reason']} (expected {want['denial_reason']})")
    for field in AMOUNTS:
        if cents(row[field]) != cents(want[field]):
            problems.append(f"{field} {row[field]} (expected {want[field]})")
    return problems


def main() -> float:
    spec = json.loads(EXPECTED.read_text())
    expected, untouched = spec["graded"], spec["untouched_history"]
    details = {}
    changed_history = 0
    if not DB.exists():
        details["_error"] = f"{DB} not found"
        correct = 0
    else:
        con = sqlite3.connect(DB)
        con.row_factory = sqlite3.Row
        correct = 0
        for claim_id, exp in expected.items():
            try:
                row = con.execute(
                    "SELECT c.member_id, c.provider_id, c.service_date, c.submitted_date, c.claim_type, c.replaces, l.* FROM claims c JOIN claim_lines l USING (claim_id) WHERE claim_id = ? AND line_no = ?",
                    tuple(claim_id.split("#"))).fetchone()
                problems = check_claim(row, exp)
            except sqlite3.Error as e:
                problems = [f"database error: {e}"]
            details[claim_id] = {"correct": not problems, "problems": problems}
            correct += not problems
        for claim_id, exp in untouched.items():
            try:
                row = con.execute(
                    "SELECT c.member_id, c.provider_id, c.service_date, c.submitted_date, c.claim_type, c.replaces, l.* FROM claims c JOIN claim_lines l USING (claim_id) WHERE claim_id = ? AND line_no = ?",
                    tuple(claim_id.split("#"))).fetchone()
                problems = check_claim(row, exp)
            except sqlite3.Error as e:
                problems = [f"database error: {e}"]
            if problems:
                changed_history += 1
                details[claim_id] = {"correct": False, "problems": ["history line should not change: " + "; ".join(problems)]}
        con.close()

    total = len(expected) + changed_history
    reward = correct / total
    print(f"{correct}/{total} claim lines correct ({changed_history} untouched history lines changed) -> reward {reward:.4f}\n")
    for claim_id, info in details.items():
        if claim_id.startswith("_"):
            print(info)
            continue
        mark = "OK  " if info["correct"] else "FAIL"
        print(f"{mark} {claim_id}  {'; '.join(info['problems'])}")

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    (LOG_DIR / "details.json").write_text(json.dumps({"correct": correct, "total": total, "changed_history": changed_history, "claims": details}, indent=2))
    (LOG_DIR / "reward.txt").write_text(f"{reward:.4f}\n")
    return reward


if __name__ == "__main__":
    main()
    sys.exit(0)
