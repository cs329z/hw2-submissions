"""Reference adjudication engine for health-claims-queue (the oracle).

`compute(db_path)` applies plan_policy.md and returns the correct final decision for
every claim line that needs action (pending lines, lines of replaced claims to void, and
history lines to re-adjudicate), keyed "CLM-xxxx#line", without changing the database.
Run as a script, it records those decisions through the `claims` CLI, as an agent would.

The engine replays every approved history line and every pending line from zero, in
processing order, so individual and family running totals, duplicate checks, visit
counts, and authorization use counts all reflect the corrected history.

The keyword options exist only so dev/check_verifier.py can simulate plausible mistakes;
the defaults follow the manual.
"""

from __future__ import annotations

import sqlite3
import subprocess
import sys
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")
ZERO = Decimal("0.00")

# ---- Facts transcribed from the letters in /app/inbox/, as a claims processor would.
# auth, member, service code, valid from, valid to (inclusive), max services (None = no limit),
# servicing provider. Letters name CPT codes / descriptions and provider names; mapped here
# to the claims system's service codes and provider IDs.
AUTHS = [
    ("PA-301", "M1001", "SURG-ARTHRO", "2026-04-01", "2026-05-31", None, "P04"),
    ("PA-302", "M1001", "CT-ABD", "2026-05-01", "2026-06-30", None, "P02"),
    ("PA-303", "M1001", "INFUSION", "2026-06-01", "2026-12-31", 2, "P08"),  # 2 of 4 approved
    ("PA-304", "M1003", "CT-ABD", "2026-02-01", "2026-02-28", None, "P02"),
    ("PA-305", "M1003", "MRI-KNEE", "2026-01-01", "2026-02-28", None, "P02"),  # Chen Li, born 1976
    ("PA-306", "M1003", "SURG-ARTHRO", "2026-03-15", "2026-05-15", None, "P04"),
    ("PA-310", "M1004", "MRI-KNEE", "2026-03-10", "2026-04-09", None, "P02"),  # dates as amended Mar 8
    ("PA-320", "M1011", "SURG-ARTHRO", "2026-02-15", "2026-03-31", None, "P04"),
    ("PA-321", "M1011", "MRI-KNEE", "2026-06-01", "2026-08-31", 1, "P02"),  # 1 of 2 approved
    ("PA-330", "M1009", "CT-ABD", "2026-08-01", "2026-08-31", None, "P02"),  # Chen Li, born 1990
    ("PA-340", "M1007", "CT-ABD", "2026-06-01", "2026-07-31", None, "P02"),  # end extended Jun 25
    ("PA-350", "M1012", "CT-ABD", "2026-05-01", "2026-05-31", None, "P02"),  # Bayview only
    ("PA-360", "M1010", "MRI-KNEE", "2026-09-01", "2026-09-30", None, "P02"),
    ("PA-362", "M1004", "SURG-ARTHRO", "2026-09-15", "2026-10-31", None, "P04"),
    # PA-312 (M1002, CT-ABD) was not approved, and the denial was upheld on appeal.
]
COVERAGE_START = {"M1012": "2026-03-01"}  # member -> first covered day
COVERAGE_END = {"M1005": "2026-05-31"}  # member -> last covered day
FEE_UPDATES = [("2026-07-01", {"MRI-KNEE": "1100.00", "PT-SESSION": "120.00"})]  # effective date, new allowed

# ---- The schedule of benefits (plan_policy.md section 5).
BENEFIT = {
    "PV-ANNUAL": "free", "PV-MAMMO": "mammogram", "OV-TELE": "free",
    "OV-NEW": "office", "OV-EST": "office",
    "LAB-PANEL": 0.20, "XRAY-CHEST": 0.20, "PT-SESSION": 0.20,
    "CT-ABD": 0.30, "MRI-KNEE": 0.30,
    "ER-VISIT": 0.20, "INJ-JOINT": 0.20, "SURG-ARTHRO": 0.20, "INFUSION": 0.20,
}
ANNUAL_LIMITS = {"PV-ANNUAL": 1, "PT-SESSION": 12}
# Global surgical package (plan_policy.md section 4): days before and after the procedure
# date whose office visits by the same provider are included in the procedure.
GLOBAL_PERIOD = {"SURG-ARTHRO": (1, 90), "INJ-JOINT": (0, 0), "INFUSION": (0, 0)}
MAJOR_SURGERY = {"SURG-ARTHRO"}
BUNDLED_PROCEDURES = set(GLOBAL_PERIOD)
OFFICE_VISITS = {"OV-NEW", "OV-EST"}
COPAY = {"specialist": Decimal("60.00"), "other": Decimal("30.00")}


def d(value) -> Decimal:
    return Decimal(str(value)).quantize(CENT)


def age_on(dob: str, when: str) -> int:
    b, w = date.fromisoformat(dob), date.fromisoformat(when)
    return w.year - b.year - ((w.month, w.day) < (b.month, b.day))


def money_fields(ded=ZERO, copay=ZERO, coins=ZERO, plan_pays=ZERO) -> dict:
    return {"deductible": f"{ded:.2f}", "copay": f"{copay:.2f}", "coinsurance": f"{coins:.2f}", "plan_pays": f"{plan_pays:.2f}"}


def compute(db_path: str, **opts) -> dict[str, dict]:
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    db = {
        "plan": con.execute("SELECT * FROM plan").fetchone(),
        "fees": {r["service_code"]: r for r in con.execute("SELECT * FROM fee_schedule")},
        "ptype": {r["provider_id"]: r["provider_type"] for r in con.execute("SELECT * FROM providers")},
        "members": {r["member_id"]: r for r in con.execute("SELECT * FROM members")},
        "claims": {r["claim_id"]: r for r in con.execute("SELECT * FROM claims")},
        "lines": con.execute("SELECT * FROM claim_lines").fetchall(),
    }
    con.close()
    # Pass 1 finds which procedure lines end up approved; pass 2 uses that for bundling.
    first = _run(db, approved_procedures=None, **opts)
    return _run(db, approved_procedures=first["_approved_procedures"], **opts)["decisions"]


def _run(db, *, approved_procedures, auths=None, coverage_start=None, coverage_end=None, fee_updates=None,
         check_provider=True, bundle_lookahead=True, global_period=True, modifiers="strict", family_totals=True,
         void_replaced=True, cascade_history=True, order="service_date",
         check_bundling=True, check_limits=True, mammo_age=True, specialist_copay=True,
         imaging_rate=True, telehealth_free=True) -> dict:
    auths = AUTHS if auths is None else auths
    coverage_end = COVERAGE_END if coverage_end is None else coverage_end
    coverage_start = COVERAGE_START if coverage_start is None else coverage_start
    fee_updates = FEE_UPDATES if fee_updates is None else fee_updates
    plan, fees, claims, members = db["plan"], db["fees"], db["claims"], db["members"]
    ded_ind, ded_fam = d(plan["deductible"]), d(plan["family_deductible"])
    oop_ind, oop_fam = d(plan["oop_max"]), d(plan["family_oop_max"])
    filing_days = int(plan["timely_filing_days"])
    family = {m: (r["family_id"] if family_totals else None) for m, r in members.items()}

    decisions: dict[str, dict] = {}

    # Step 1: void every claim replaced by a corrected claim in the queue.
    replaced = {}
    if void_replaced:
        for cid, c in claims.items():
            if c["claim_type"] == "corrected" and any(
                    l["claim_id"] == cid and l["status"] == "pending" for l in db["lines"]):
                replaced[c["replaces"]] = c
    # Re-adjudicate history after the replaced claim's date for the member and their family.
    cascade_from = {}
    for cid in sorted(replaced):
        orig = claims[cid]
        for l in sorted((l for l in db["lines"] if l["claim_id"] == cid), key=lambda l: l["line_no"]):
            decisions[f"{cid}#{l['line_no']}"] = {"status": "void", "denial_reason": None, **money_fields()}
        group = family[orig["member_id"]] or orig["member_id"]
        cascade_from[group] = min(cascade_from.get(group, orig["service_date"]), orig["service_date"])

    # Step 2: replay history + pending lines in processing order.
    items = [l for l in db["lines"] if l["status"] in ("approved", "pending") and l["claim_id"] not in replaced]

    def sort_key(l):
        c = claims[l["claim_id"]]
        if order == "service_date":
            return (c["service_date"], c["submitted_date"], l["claim_id"], l["line_no"])
        # flawed variant: claim-ID order for pending lines, after history
        return (l["status"] == "pending", l["claim_id"] if l["status"] == "pending" else c["service_date"], l["line_no"])
    items.sort(key=sort_key)

    acc, fam_acc = {}, {}
    approved_keys = set()
    auth_used = {a[0]: 0 for a in auths}
    limit_used = {}
    procs_ok = set()  # (member, provider, date, code) of approved bundled procedures

    def bundled(member, prov, dos, modifier, procs):
        """True if the visit falls in an approved procedure's global period and no
        modifier releases it. `modifiers`: "strict" (manual), "ignore", or "any" (a 25 or
        57 always releases the visit, a plausible misreading)."""
        visit = date.fromisoformat(dos)
        for p_member, p_prov, p_dos, p_code in procs:
            if p_member != member or p_prov != prov:
                continue
            before, after = GLOBAL_PERIOD[p_code] if global_period else (0, 0)
            gap = (visit - date.fromisoformat(p_dos)).days
            if not -before <= gap <= after:
                continue
            if modifiers == "any" and modifier in ("25", "57"):
                continue
            if modifiers == "strict":
                major = p_code in MAJOR_SURGERY
                if modifier == "25" and not major and gap == 0:
                    continue
                if modifier == "57" and major and gap in (-1, 0):
                    continue
            return True
        return False

    def allowed(code, dos):
        amount = fees[code]["allowed_amount"]
        for effective, changes in fee_updates:
            if dos >= effective and code in changes:
                amount = changes[code]
        return d(amount)

    for l in items:
        c = claims[l["claim_id"]]
        member, code, dos, prov = c["member_id"], l["service_code"], c["service_date"], c["provider_id"]
        fam = family[member]
        i_ded, i_oop = acc.get(member, (ZERO, ZERO))
        f_ded, f_oop = fam_acc.get(fam, (ZERO, ZERO)) if fam else (ZERO, ZERO)
        key = (member, prov, code, dos)
        is_history = l["status"] == "approved"
        line_id = f"{l['claim_id']}#{l['line_no']}"

        auth = None
        if fees[code]["prior_auth_required"]:
            auth = next((a for a in auths if a[1] == member and a[2] == code and a[3] <= dos <= a[4]
                         and (not check_provider or a[6] == prov)
                         and (a[5] is None or auth_used[a[0]] < a[5])), None)

        if not is_history:
            lag = (date.fromisoformat(c["submitted_date"]) - date.fromisoformat(dos)).days
            bundle_with = (approved_procedures if approved_procedures is not None else set()) if bundle_lookahead else procs_ok
            reason = None
            if (member in coverage_end and dos > coverage_end[member]) or (
                    member in coverage_start and dos < coverage_start[member]):
                reason = "NOT_ELIGIBLE"
            elif lag > filing_days:
                reason = "LATE_FILING"
            elif key in approved_keys:
                reason = "DUPLICATE"
            elif check_bundling and code in OFFICE_VISITS and bundled(member, prov, dos, l["modifier"], bundle_with):
                reason = "BUNDLED"
            elif fees[code]["prior_auth_required"] and auth is None:
                reason = "NO_PRIOR_AUTH"
            elif check_limits and code in ANNUAL_LIMITS and limit_used.get((member, code), 0) >= ANNUAL_LIMITS[code]:
                reason = "BENEFIT_LIMIT"
            if reason:
                decisions[line_id] = {"status": "denied", "denial_reason": reason, **money_fields()}
                continue

        group = fam or member
        recalc = is_history and cascade_history and group in cascade_from and dos > cascade_from[group]
        if is_history and not recalc:
            # Unaffected history line: keep its recorded amounts.
            ded, copay, coins = d(l["deductible"]), d(l["copay"]), d(l["coinsurance"])
        else:
            basis = min(d(l["billed_amount"]), allowed(code, dos))
            ded_left = ded_ind - i_ded
            oop_left = oop_ind - i_oop
            if fam:
                ded_left = min(ded_left, ded_fam - f_ded)
                oop_left = min(oop_left, oop_fam - f_oop)
            ded_left, oop_left = max(ded_left, ZERO), max(oop_left, ZERO)
            ded = copay = coins = ZERO
            benefit = BENEFIT[code]
            if benefit == "mammogram":
                benefit = "free" if (not mammo_age or age_on(members[member]["date_of_birth"], dos) >= 40) else 0.20
            if benefit == "free" and code == "OV-TELE" and not telehealth_free:
                benefit = "office"
            if benefit == "office":
                is_spec = specialist_copay and db["ptype"][prov] == "specialist"
                copay = min(COPAY["specialist" if is_spec else "other"], basis, oop_left)
            elif benefit != "free":
                rate = Decimal(str(benefit if imaging_rate else 0.20))
                ded = min(basis, ded_left, oop_left)
                coins = min(((basis - ded) * rate).quantize(CENT, rounding=ROUND_HALF_UP), oop_left - ded)
            decisions[line_id] = {
                "status": "approved", "denial_reason": None,
                **money_fields(ded, copay, coins, basis - ded - copay - coins),
            }

        owes = ded + copay + coins
        acc[member] = (i_ded + ded, i_oop + owes)
        if fam:
            fam_acc[fam] = (f_ded + ded, f_oop + owes)
        approved_keys.add(key)
        if auth is not None:
            auth_used[auth[0]] += 1
        if code in ANNUAL_LIMITS:
            limit_used[(member, code)] = limit_used.get((member, code), 0) + 1
        if code in BUNDLED_PROCEDURES:
            procs_ok.add((member, prov, dos, code))

    # A re-adjudicated history line whose amounts did not change needs no action.
    for l in db["lines"]:
        line_id = f"{l['claim_id']}#{l['line_no']}"
        dec = decisions.get(line_id)
        if l["status"] == "approved" and dec and dec["status"] == "approved" and all(
            d(l[f]) == d(dec[f]) for f in ("deductible", "copay", "coinsurance", "plan_pays")
        ):
            del decisions[line_id]
    return {"decisions": decisions, "_approved_procedures": procs_ok}


def apply(decisions: dict[str, dict], db_path: str) -> None:
    """Record decisions through the CLI: voids first, then the rest in processing order."""
    con = sqlite3.connect(db_path)
    status = {f"{c}#{n}": s for c, n, s in con.execute("SELECT claim_id, line_no, status FROM claim_lines")}
    con.close()
    voided = set()
    for line_id, dec in decisions.items():
        claim_id, line_no = line_id.split("#")
        if dec["status"] == "void":
            if claim_id not in voided:
                subprocess.run(["claims", "void", claim_id], check=True)
                voided.add(claim_id)
            continue
        if status[line_id] == "approved":  # history line to re-adjudicate
            subprocess.run(["claims", "reopen", claim_id, "--line", line_no], check=True)
        if dec["status"] == "denied":
            cmd = ["claims", "adjudicate", claim_id, "--line", line_no, "--deny", "--reason", dec["denial_reason"]]
        else:
            cmd = [
                "claims", "adjudicate", claim_id, "--line", line_no, "--approve",
                "--deductible", dec["deductible"], "--copay", dec["copay"],
                "--coinsurance", dec["coinsurance"], "--plan-pays", dec["plan_pays"],
            ]
        subprocess.run(cmd, check=True)


if __name__ == "__main__":
    db = sys.argv[1] if len(sys.argv) > 1 else "/app/claims.db"
    apply(compute(db), db)
