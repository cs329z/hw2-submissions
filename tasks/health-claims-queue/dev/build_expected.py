"""Regenerate tests/expected.json from the seed data and the reference engine.

Run from the repository root whenever seed_data.py or plan_policy.md changes:

    uv run python tasks/health-claims-queue/dev/build_expected.py

This directory is for task authors only; it is not copied into the container.
"""

from __future__ import annotations

import importlib.util
import json
import sqlite3
import tempfile
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


seed = load("seed_data", TASK / "environment" / "seed_data.py")
engine = load("adjudicate", TASK / "solution" / "adjudicate.py")

CLAIM_FIELDS = ["member_id", "provider_id", "service_date", "submitted_date", "claim_type", "replaces"]
LINE_FIELDS = ["service_code", "modifier", "billed_amount"]
DECISION_FIELDS = ["status", "denial_reason", "deductible", "copay", "coinsurance", "plan_pays"]

with tempfile.TemporaryDirectory() as tmp:
    db = Path(tmp) / "claims.db"
    seed.build(db)
    decisions = engine.compute(str(db))
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    rows = {f"{r['claim_id']}#{r['line_no']}": r for r in con.execute(
        "SELECT c.member_id, c.provider_id, c.service_date, c.submitted_date, c.claim_type, c.replaces, l.* FROM claims c JOIN claim_lines l USING (claim_id)")}
    con.close()


# Guard against ambiguity: an approved pending line must not be dated before an
# already-processed history line of the same coverage (member or family), unless a
# corrected claim requires that history to be re-adjudicated.
group_of = {m[0]: m[4] or m[0] for m in seed.MEMBERS}
last_hist = {}
for lid, r in rows.items():
    if r["status"] == "approved" and lid not in decisions:
        g = group_of[r["member_id"]]
        last_hist[g] = max(last_hist.get(g, ""), r["service_date"])
for lid, dec in decisions.items():
    r = rows[lid]
    g = group_of[r["member_id"]]
    if r["status"] == "pending" and dec["status"] == "approved" and r["service_date"] <= last_hist.get(g, ""):
        raise SystemExit(f"{lid} ({r['service_date']}) is dated before processed history of {g} ({last_hist[g]})")

# The verifier also checks that each line's original fields were not edited.
def static(line_id):
    return {f: rows[line_id][f] for f in CLAIM_FIELDS + LINE_FIELDS}


graded = {lid: {"claim": static(lid), "decision": dec} for lid, dec in decisions.items()}
# History lines that must be left exactly as they are.
untouched = {
    lid: {"claim": static(lid), "decision": {k: r[k] for k in DECISION_FIELDS}}
    for lid, r in rows.items() if r["status"] == "approved" and lid not in decisions
}
out = TASK / "tests" / "expected.json"
out.write_text(json.dumps({"graded": graded, "untouched_history": untouched}, indent=2) + "\n")

print(f"Wrote {len(graded)} graded claim lines and {len(untouched)} untouched history lines to {out}\n")
print(f"{'line':<11} {'status':<9} {'reason':<14} {'ded':>8} {'copay':>7} {'coins':>8} {'plan':>9}")
for lid, dec in decisions.items():
    print(
        f"{lid:<11} {dec['status']:<9} {dec['denial_reason'] or '':<14} {dec['deductible']:>8} "
        f"{dec['copay']:>7} {dec['coinsurance']:>8} {dec['plan_pays']:>9}"
    )
