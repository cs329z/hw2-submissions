import sqlite3
import subprocess
import sys
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")

def money(val):
    return Decimal(str(val) if val is not None else "0").quantize(CENT)

def fmt(val):
    return f"{Decimal(str(val)).quantize(CENT, rounding=ROUND_HALF_UP):.2f}"

def run_cmd(cmd):
    res = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"Error running: {cmd}\nOutput: {res.stdout}\nError: {res.stderr}")
        sys.exit(1)
    return res.stdout.strip()

con = sqlite3.connect('/app/claims.db')
con.row_factory = sqlite3.Row

# Static reference data
plan = con.execute("SELECT * FROM plan").fetchone()
providers = {r["provider_id"]: dict(r) for r in con.execute("SELECT * FROM providers").fetchall()}
members = {r["member_id"]: dict(r) for r in con.execute("SELECT * FROM members").fetchall()}
base_fee_schedule = {r["service_code"]: dict(r) for r in con.execute("SELECT * FROM fee_schedule").fetchall()}

def get_allowed_amount(service_code, service_date):
    if service_date >= "2026-07-01":
        if service_code == "MRI-KNEE":
            return Decimal("1100.00")
        if service_code == "PT-SESSION":
            return Decimal("120.00")
    return money(base_fee_schedule[service_code]["allowed_amount"])

def is_eligible(member_id, service_date):
    if member_id == "M1012" and service_date < "2026-03-01":
        return False
    if member_id == "M1005" and service_date > "2026-05-31":
        return False
    return True

prior_auth_defs = [
    {"auth_id": "PA-305", "member_id": "M1003", "provider_id": "P02", "service_code": "MRI-KNEE", "start": "2026-01-01", "end": "2026-02-28", "limit": None},
    {"auth_id": "PA-304", "member_id": "M1003", "provider_id": "P02", "service_code": "CT-ABD", "start": "2026-02-01", "end": "2026-02-28", "limit": None},
    {"auth_id": "PA-320", "member_id": "M1011", "provider_id": "P04", "service_code": "SURG-ARTHRO", "start": "2026-02-15", "end": "2026-03-31", "limit": None},
    {"auth_id": "PA-310", "member_id": "M1004", "provider_id": "P02", "service_code": "MRI-KNEE", "start": "2026-03-10", "end": "2026-04-09", "limit": None},
    {"auth_id": "PA-306", "member_id": "M1003", "provider_id": "P04", "service_code": "SURG-ARTHRO", "start": "2026-03-15", "end": "2026-05-15", "limit": None},
    {"auth_id": "PA-301", "member_id": "M1001", "provider_id": "P04", "service_code": "SURG-ARTHRO", "start": "2026-04-01", "end": "2026-05-31", "limit": None},
    {"auth_id": "PA-302", "member_id": "M1001", "provider_id": "P02", "service_code": "CT-ABD", "start": "2026-05-01", "end": "2026-06-30", "limit": None},
    {"auth_id": "PA-350", "member_id": "M1012", "provider_id": "P02", "service_code": "CT-ABD", "start": "2026-05-01", "end": "2026-05-31", "limit": None},
    {"auth_id": "PA-303", "member_id": "M1001", "provider_id": "P08", "service_code": "INFUSION", "start": "2026-06-01", "end": "2026-12-31", "limit": 2},
    {"auth_id": "PA-340", "member_id": "M1007", "provider_id": "P02", "service_code": "CT-ABD", "start": "2026-06-01", "end": "2026-07-31", "limit": None},
    {"auth_id": "PA-321", "member_id": "M1011", "provider_id": "P02", "service_code": "MRI-KNEE", "start": "2026-06-01", "end": "2026-08-31", "limit": 1},
    {"auth_id": "PA-330", "member_id": "M1009", "provider_id": "P02", "service_code": "CT-ABD", "start": "2026-08-01", "end": "2026-08-31", "limit": None},
    {"auth_id": "PA-362", "member_id": "M1004", "provider_id": "P04", "service_code": "SURG-ARTHRO", "start": "2026-09-15", "end": "2026-10-31", "limit": None},
    {"auth_id": "PA-360", "member_id": "M1010", "provider_id": "P02", "service_code": "MRI-KNEE", "start": "2026-09-01", "end": "2026-09-30", "limit": None},
]

pa_usage = {pa["auth_id"]: 0 for pa in prior_auth_defs}

def check_pa(member_id, provider_id, service_code, service_date):
    if not base_fee_schedule[service_code]["prior_auth_required"]:
        return True, None
    for pa in prior_auth_defs:
        if pa["member_id"] == member_id and pa["provider_id"] == provider_id and pa["service_code"] == service_code:
            if pa["start"] <= service_date <= pa["end"]:
                if pa["limit"] is None or pa_usage[pa["auth_id"]] < pa["limit"]:
                    return True, pa["auth_id"]
    return False, None

# Get all non-void claims
all_claims = con.execute("SELECT * FROM claims WHERE status != 'void'").fetchall()
all_claims = [dict(c) for c in all_claims]

# Claim lines by claim_id
all_lines = con.execute("SELECT * FROM claim_lines ORDER BY claim_id, line_no").fetchall()
lines_by_claim = {}
for l in all_lines:
    lines_by_claim.setdefault(l["claim_id"], []).append(dict(l))

# Sort claims in processing order
all_claims.sort(key=lambda c: (c["service_date"], c["submitted_date"], c["claim_id"]))

approved_lines_keys = set()
benefit_counts = {m: {} for m in members}
approved_procedures = []

# Fetch live accumulators directly using SQL/helper
def get_accumulators(member_id):
    con_live = sqlite3.connect('/app/claims.db')
    con_live.row_factory = sqlite3.Row
    acc = con_live.execute("SELECT * FROM accumulators WHERE member_id = ?", (member_id,)).fetchone()
    fam = None
    fam_id = members[member_id]["family_id"]
    if fam_id:
        fam = con_live.execute("SELECT * FROM family_accumulators WHERE family_id = ?", (fam_id,)).fetchone()
    return acc, fam

count_adjudicated = 0

for c in all_claims:
    cid = c["claim_id"]
    mid = c["member_id"]
    pid = c["provider_id"]
    s_date = c["service_date"]
    sub_date = c["submitted_date"]
    lines = lines_by_claim[cid]
    lines.sort(key=lambda l: l["line_no"])

    claim_denial = None
    if not is_eligible(mid, s_date):
        claim_denial = "NOT_ELIGIBLE"
    elif (datetime.strptime(sub_date, "%Y-%m-%d") - datetime.strptime(s_date, "%Y-%m-%d")).days > 90:
        claim_denial = "LATE_FILING"

    for l in lines:
        lno = l["line_no"]
        scode = l["service_code"]
        mod = l["modifier"]
        billed = money(l["billed_amount"])

        # Check current status in DB
        con_live = sqlite3.connect('/app/claims.db')
        con_live.row_factory = sqlite3.Row
        curr_line = con_live.execute("SELECT * FROM claim_lines WHERE claim_id = ? AND line_no = ?", (cid, lno)).fetchone()

        if curr_line["status"] == "approved":
            # Approved history line: record its effect on state
            approved_lines_keys.add((mid, pid, scode, s_date))
            benefit_counts[mid][scode] = benefit_counts[mid].get(scode, 0) + 1
            if scode in ("SURG-ARTHRO", "INJ-JOINT", "INFUSION"):
                approved_procedures.append({"member_id": mid, "provider_id": pid, "service_code": scode, "service_date": s_date})
            ok, pa_id = check_pa(mid, pid, scode, s_date)
            if pa_id:
                pa_usage[pa_id] += 1
            continue
        elif curr_line["status"] == "denied":
            continue
        elif curr_line["status"] == "void":
            continue

        # Line is pending! Needs adjudication.
        # Check denials:
        if claim_denial:
            cmd = f"claims adjudicate {cid} --line {lno} --deny --reason {claim_denial}"
            run_cmd(cmd)
            count_adjudicated += 1
            continue

        if (mid, pid, scode, s_date) in approved_lines_keys:
            cmd = f"claims adjudicate {cid} --line {lno} --deny --reason DUPLICATE"
            run_cmd(cmd)
            count_adjudicated += 1
            continue

        bundled = False
        if scode in ("OV-NEW", "OV-EST"):
            v_date = datetime.strptime(s_date, "%Y-%m-%d")
            for proc in approved_procedures:
                if proc["member_id"] == mid and proc["provider_id"] == pid:
                    p_date = datetime.strptime(proc["service_date"], "%Y-%m-%d")
                    diff_days = (v_date - p_date).days
                    p_code = proc["service_code"]
                    if p_code == "SURG-ARTHRO":
                        if -1 <= diff_days <= 90:
                            if mod == "57" and -1 <= diff_days <= 0:
                                pass
                            else:
                                bundled = True
                                break
                    elif p_code in ("INJ-JOINT", "INFUSION"):
                        if diff_days == 0:
                            if mod == "25":
                                pass
                            else:
                                bundled = True
                                break
        if bundled:
            cmd = f"claims adjudicate {cid} --line {lno} --deny --reason BUNDLED"
            run_cmd(cmd)
            count_adjudicated += 1
            continue

        pa_ok, pa_id = check_pa(mid, pid, scode, s_date)
        if not pa_ok:
            cmd = f"claims adjudicate {cid} --line {lno} --deny --reason NO_PRIOR_AUTH"
            run_cmd(cmd)
            count_adjudicated += 1
            continue

        if scode == "PV-ANNUAL" and benefit_counts[mid].get(scode, 0) >= 1:
            cmd = f"claims adjudicate {cid} --line {lno} --deny --reason BENEFIT_LIMIT"
            run_cmd(cmd)
            count_adjudicated += 1
            continue
        if scode == "PT-SESSION" and benefit_counts[mid].get(scode, 0) >= 12:
            cmd = f"claims adjudicate {cid} --line {lno} --deny --reason BENEFIT_LIMIT"
            run_cmd(cmd)
            count_adjudicated += 1
            continue

        # APPROVED! Compute cost sharing using live accumulators
        allowed = get_allowed_amount(scode, s_date)
        payment_basis = min(billed, allowed)

        acc, fam = get_accumulators(mid)
        rem_ded = Decimal("1000.00") - money(acc["deductible_met"])
        rem_oop = Decimal("3000.00") - money(acc["oop_spent"])
        if fam:
            fam_rem_ded = Decimal("2000.00") - money(fam["deductible_met"])
            fam_rem_oop = Decimal("6000.00") - money(fam["oop_spent"])
            rem_ded = min(rem_ded, fam_rem_ded)
            rem_oop = min(rem_oop, fam_rem_oop)
        rem_ded = max(Decimal("0.00"), rem_ded)
        rem_oop = max(Decimal("0.00"), rem_oop)

        dob = datetime.strptime(members[mid]["date_of_birth"], "%Y-%m-%d")
        dos = datetime.strptime(s_date, "%Y-%m-%d")
        age = dos.year - dob.year - ((dos.month, dos.day) < (dob.month, dob.day))

        if scode in ("PV-ANNUAL", "OV-TELE") or (scode == "PV-MAMMO" and age >= 40):
            ded = Decimal("0.00")
            copay = Decimal("0.00")
            coins = Decimal("0.00")
            plan_pays = payment_basis
        elif scode in ("OV-NEW", "OV-EST"):
            nominal_copay = Decimal("60.00") if providers[pid]["provider_type"] == "specialist" else Decimal("30.00")
            copay = min(nominal_copay, payment_basis, rem_oop)
            ded = Decimal("0.00")
            coins = Decimal("0.00")
            plan_pays = payment_basis - copay
        else:
            copay = Decimal("0.00")
            coins_rate = Decimal("0.30") if scode in ("CT-ABD", "MRI-KNEE") else Decimal("0.20")
            ded = min(payment_basis, rem_ded, rem_oop)
            remaining_basis = payment_basis - ded
            raw_coins = (remaining_basis * coins_rate).quantize(CENT, rounding=ROUND_HALF_UP)
            rem_oop_after_ded = rem_oop - ded
            coins = min(raw_coins, rem_oop_after_ded)
            plan_pays = payment_basis - ded - coins

        cmd = (f"claims adjudicate {cid} --line {lno} --approve "
               f"--deductible {fmt(ded)} --copay {fmt(copay)} --coinsurance {fmt(coins)} --plan-pays {fmt(plan_pays)}")
        run_cmd(cmd)
        count_adjudicated += 1

        approved_lines_keys.add((mid, pid, scode, s_date))
        benefit_counts[mid][scode] = benefit_counts[mid].get(scode, 0) + 1
        if scode in ("SURG-ARTHRO", "INJ-JOINT", "INFUSION"):
            approved_procedures.append({"member_id": mid, "provider_id": pid, "service_code": scode, "service_date": s_date})
        if pa_id:
            pa_usage[pa_id] += 1

print(f"\nFinished adjudicating! Total lines processed: {count_adjudicated}")