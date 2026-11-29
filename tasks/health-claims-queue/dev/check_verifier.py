"""Try to break the verifier: score plausible wrong and alternative solutions.

Run from the repository root:

    uv run python tasks/health-claims-queue/dev/check_verifier.py

Each scenario builds a fresh starting database, applies a flawed (or alternative)
adjudication strategy, and runs the real verifier against it. A strong verifier
gives the do-nothing case 0, every flawed strategy less than 1, and every correct
strategy 1.
"""

from __future__ import annotations

import importlib.util
import os
import sqlite3
import subprocess
import sys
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


def status_of(db: str) -> dict[str, str]:
    con = sqlite3.connect(db)
    out = {f"{c}#{n}": st for c, n, st in con.execute("SELECT claim_id, line_no, status FROM claim_lines")}
    con.close()
    return out


def record_with_cli(db: str, decisions: dict) -> None:
    env = {**os.environ, "CLAIMS_DB": db}
    cli = [sys.executable, str(TASK / "environment" / "claims_cli.py")]
    status = status_of(db)
    voided = set()
    for lid, dec in decisions.items():
        cid, n = lid.split("#")
        if dec["status"] == "void":
            if cid not in voided:
                subprocess.run(cli + ["void", cid], env=env, check=True, capture_output=True)
                voided.add(cid)
            continue
        if status[lid] == "approved":
            subprocess.run(cli + ["reopen", cid, "--line", n], env=env, check=True, capture_output=True)
        if dec["status"] == "denied":
            args = ["adjudicate", cid, "--line", n, "--deny", "--reason", dec["denial_reason"]]
        else:
            args = ["adjudicate", cid, "--line", n, "--approve", "--deductible", dec["deductible"], "--copay", dec["copay"],
                    "--coinsurance", dec["coinsurance"], "--plan-pays", dec["plan_pays"]]
        subprocess.run(cli + args, env=env, check=True, capture_output=True)


def record_with_sql(db: str, decisions: dict) -> None:
    """Alternative correct approach: write decisions straight into the database."""
    con = sqlite3.connect(db)
    for lid, dec in decisions.items():
        cid, n = lid.split("#")
        con.execute(
            "UPDATE claim_lines SET status=?, denial_reason=?, deductible=?, copay=?, coinsurance=?, plan_pays=? "
            "WHERE claim_id=? AND line_no=?",
            (dec["status"], dec["denial_reason"], dec["deductible"], dec["copay"], dec["coinsurance"], dec["plan_pays"], cid, int(n)),
        )
    con.commit()
    con.close()


def swap_auth(auth_id: str, **changes):
    fields = ["auth", "member", "code", "start", "end", "limit", "provider"]
    out = []
    for a in engine.AUTHS:
        if a[0] == auth_id:
            a = tuple(changes.get(f, v) for f, v in zip(fields, a))
        out.append(a)
    return out


def sql(db: str, statement: str) -> None:
    con = sqlite3.connect(db)
    con.execute(statement)
    con.commit()
    con.close()


def score(db: str) -> str:
    with tempfile.TemporaryDirectory() as logs:
        env = {**os.environ, "CLAIMS_DB": db, "VERIFIER_LOG_DIR": logs}
        subprocess.run([sys.executable, str(TASK / "tests" / "test_outputs.py")], env=env, check=True, capture_output=True)
        return Path(logs, "reward.txt").read_text().strip()


SCENARIOS = [
    # name, engine options (None = do nothing), recorder, extra damage after recording
    ("Do nothing", None, None, None),
    ("Correct, via CLI", {}, record_with_cli, None),
    ("Correct, via direct SQL (alternative approach)", {}, record_with_sql, None),
    ("Process pending claims in claim-ID order", dict(order="claim_id"), record_with_cli, None),
    ("Ignore the eligibility notice", dict(coverage_end={}), record_with_cli, None),
    ("Ignore the two-session infusion limit", dict(auths=swap_auth("PA-303", limit=None)), record_with_cli, None),
    ("Use PA-310's original dates, not the amendment", dict(auths=swap_auth("PA-310", start="2026-03-01", end="2026-03-31")), record_with_cli, None),
    ("Read the PA-312 denial letter as an approval", dict(auths=engine.AUTHS + [("PA-312", "M1002", "CT-ABD", "2026-05-01", "2026-12-31", None, "P02")]), record_with_cli, None),
    ("Use requested, not approved, count (PA-321: 2 not 1)", dict(auths=swap_auth("PA-321", limit=2)), record_with_cli, None),
    ("Ignore the PA-340 extension", dict(auths=swap_auth("PA-340", end="2026-06-30")), record_with_cli, None),
    ("Ignore the servicing provider on authorizations", dict(check_provider=False), record_with_cli, None),
    ("Ignore the coverage start date (new enrollee)", dict(coverage_start={}), record_with_cli, None),
    ("Process corrected claims without voiding originals", dict(void_replaced=False), record_with_cli, None),
    ("Void originals but don't re-adjudicate history", dict(cascade_history=False), record_with_cli, None),
    ("Ignore family deductible / out-of-pocket totals", dict(family_totals=False), record_with_cli, None),
    ("No bundling at all", dict(check_bundling=False), record_with_cli, None),
    ("Same-day bundling only (no global period)", dict(global_period=False), record_with_cli, None),
    ("Ignore modifiers 25 and 57", dict(modifiers="ignore"), record_with_cli, None),
    ("Any 25 or 57 modifier releases the visit", dict(modifiers="any"), record_with_cli, None),
    ("Bundle only with procedures already approved (no lookahead)", dict(bundle_lookahead=False), record_with_cli, None),
    ("No visit limits (PT 12, one annual exam)", dict(check_limits=False), record_with_cli, None),
    ("Mammograms always preventive (ignore age 40)", dict(mammo_age=False), record_with_cli, None),
    ("Flat $30 copay, no specialist rate", dict(specialist_copay=False), record_with_cli, None),
    ("20% coinsurance on imaging, not 30%", dict(imaging_rate=False), record_with_cli, None),
    ("Telehealth charged an office copay", dict(telehealth_free=False), record_with_cli, None),
    ("Ignore the July 1 fee update", dict(fee_updates=[]), record_with_cli, None),
    ("Apply PA-330 to the wrong Chen Li", dict(auths=swap_auth("PA-330", member="M1003")), record_with_cli, None),
    ("Correct, but billed amount edited on CLM-5009", {}, record_with_cli, "UPDATE claim_lines SET billed_amount='25.00' WHERE claim_id='CLM-5009'"),
    ("Correct, but untouched history claim CLM-4001 changed", {}, record_with_cli, "UPDATE claim_lines SET coinsurance='5.00' WHERE claim_id='CLM-4001'"),
]

print(f"{'Scenario':<56} reward")
for name, opts, recorder, damage in SCENARIOS:
    with tempfile.TemporaryDirectory() as tmp:
        db = str(Path(tmp) / "claims.db")
        seed.build(Path(db))
        if opts is not None:
            recorder(db, engine.compute(db, **opts))
        if damage:
            sql(db, damage)
        print(f"{name:<56} {score(db)}")
