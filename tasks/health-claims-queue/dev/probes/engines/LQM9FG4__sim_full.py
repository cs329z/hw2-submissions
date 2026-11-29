import sqlite3
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")
def fmt(val):
    return str(val.quantize(CENT, rounding=ROUND_HALF_UP))

def money(val):
    return Decimal(str(val) if val is not None else "0").quantize(CENT)

def run_simulation():
    con = sqlite3.connect('/app/claims.db')
    con.row_factory = sqlite3.Row

    # Members info
    members_raw = con.execute("SELECT * FROM members").fetchall()
    members = {}
    for m in members_raw:
        members[m["member_id"]] = {
            "name": m["name"],
            "dob": m["date_of_birth"],
            "coverage_tier": m["coverage_tier"],
            "family_id": m["family_id"]
        }

    # Providers info
    providers_raw = con.execute("SELECT * FROM providers").fetchall()
    providers = {p["provider_id"]: p["provider_type"] for p in providers_raw}

    # Fee schedule updates from inbox
    # MRI-KNEE (73721): 1200.00 before 2026-07-01, 1100.00 on/after 2026-07-01
    # PT-SESSION (97110): 110.00 before 2026-07-01, 120.00 on/after 2026-07-01
    # All others from DB:
    base_fees = {r["service_code"]: money(r["allowed_amount"]) for r in con.execute("SELECT * FROM fee_schedule").fetchall()}
    pa_required = {r["service_code"]: bool(r["prior_auth_required"]) for r in con.execute("SELECT * FROM fee_schedule").fetchall()}

    def get_allowed_amount(service_code, service_date):
        if service_code == 'MRI-KNEE':
            return Decimal('1100.00') if service_date >= '2026-07-01' else Decimal('1200.00')
        if service_code == 'PT-SESSION':
            return Decimal('120.00') if service_date >= '2026-07-01' else Decimal('110.00')
        return base_fees[service_code]

    # Eligibility rules
    # M1012: effective 2026-03-01 to 2026-12-31
    # M1005: effective 2026-01-01 to 2026-05-31
    # all others: 2026-01-01 to 2026-12-31
    def is_eligible(member_id, service_date):
        if member_id == 'M1012' and service_date < '2026-03-01':
            return False
        if member_id == 'M1005' and service_date > '2026-05-31':
            return False
        return True

    # Prior Authorizations
    # We maintain PA definitions and usage count.
    pa_definitions = [
        # PA-305
        {"id": "PA-305", "member_id": "M1003", "provider_id": "P02", "service_code": "MRI-KNEE", "start": "2026-01-01", "end": "2026-02-28", "limit": None},
        # PA-304
        {"id": "PA-304", "member_id": "M1003", "provider_id": "P02", "service_code": "CT-ABD", "start": "2026-02-01", "end": "2026-02-28", "limit": None},
        # PA-320
        {"id": "PA-320", "member_id": "M1011", "provider_id": "P04", "service_code": "SURG-ARTHRO", "start": "2026-02-15", "end": "2026-03-31", "limit": None},
        # PA-310 (amended start: 2026-03-10, end: 2026-04-09)
        {"id": "PA-310", "member_id": "M1004", "provider_id": "P02", "service_code": "MRI-KNEE", "start": "2026-03-10", "end": "2026-04-09", "limit": None},
        # PA-306
        {"id": "PA-306", "member_id": "M1003", "provider_id": "P04", "service_code": "SURG-ARTHRO", "start": "2026-03-15", "end": "2026-05-15", "limit": None},
        # PA-301
        {"id": "PA-301", "member_id": "M1001", "provider_id": "P04", "service_code": "SURG-ARTHRO", "start": "2026-04-01", "end": "2026-05-31", "limit": None},
        # PA-302
        {"id": "PA-302", "member_id": "M1001", "provider_id": "P02", "service_code": "CT-ABD", "start": "2026-05-01", "end": "2026-06-30", "limit": None},
        # PA-350
        {"id": "PA-350", "member_id": "M1012", "provider_id": "P02", "service_code": "CT-ABD", "start": "2026-05-01", "end": "2026-05-31", "limit": None},
        # PA-303 (units=2)
        {"id": "PA-303", "member_id": "M1001", "provider_id": "P08", "service_code": "INFUSION", "start": "2026-06-01", "end": "2026-12-31", "limit": 2},
        # PA-340 (extended to 2026-07-31)
        {"id": "PA-340", "member_id": "M1007", "provider_id": "P02", "service_code": "CT-ABD", "start": "2026-06-01", "end": "2026-07-31", "limit": None},
        # PA-321 (units=1)
        {"id": "PA-321", "member_id": "M1011", "provider_id": "P02", "service_code": "MRI-KNEE", "start": "2026-06-01", "end": "2026-08-31", "limit": 1},
        # PA-330
        {"id": "PA-330", "member_id": "M1009", "provider_id": "P02", "service_code": "CT-ABD", "start": "2026-08-01", "end": "2026-08-31", "limit": None},
        # PA-362
        {"id": "PA-362", "member_id": "M1004", "provider_id": "P04", "service_code": "SURG-ARTHRO", "start": "2026-09-15", "end": "2026-10-31", "limit": None},
        # PA-360
        {"id": "PA-360", "member_id": "M1010", "provider_id": "P02", "service_code": "MRI-KNEE", "start": "2026-09-01", "end": "2026-09-30", "limit": None},
    ]

    # Accumulators state
    # mem_ded, mem_oop, fam_ded, fam_oop
    mem_ded = {m: Decimal("0.00") for m in members}
    mem_oop = {m: Decimal("0.00") for m in members}
    fam_ded = {"F01": Decimal("0.00"), "F03": Decimal("0.00"), "F04": Decimal("0.00"), "F05": Decimal("0.00")}
    fam_oop = {"F01": Decimal("0.00"), "F03": Decimal("0.00"), "F04": Decimal("0.00"), "F05": Decimal("0.00")}

    # PA usage tracker
    pa_used = {pa["id"]: 0 for pa in pa_definitions}

    # Benefit limit trackers: member_id -> count of approved PV-ANNUAL, PT-SESSION
    annual_exam_count = {m: 0 for m in members}
    pt_count = {m: 0 for m in members}

    # Approved lines list for duplicate and bundled checks:
    # Each entry: {
    #   claim_id, line_no, member_id, provider_id, service_date, service_code, modifier,
    #   status ('approved')
    # }
    approved_lines = []

    # Replaced claims handling:
    # We know CLM-5019 replaces CLM-4003 (M1005). CLM-4003 is voided.
    # CLM-5021 replaces CLM-5008 (M1004). CLM-5008 is pending, so voided.
    # All claims to process in order:
    all_claims = con.execute("SELECT * FROM claims ORDER BY service_date, submitted_date, claim_id").fetchall()

    decisions = {} # (claim_id, line_no) -> dict of decision fields

    for cl in all_claims:
        cid = cl["claim_id"]
        mid = cl["member_id"]
        pid = cl["provider_id"]
        sdate = cl["service_date"]
        subdate = cl["submitted_date"]
        ctype = cl["claim_type"]
        replaces = cl["replaces"]

        # If claim is replaced (CLM-4003 or CLM-5008), it is VOID.
        if cid in ("CLM-4003", "CLM-5008"):
            # Void this claim
            lines = con.execute("SELECT * FROM claim_lines WHERE claim_id = ? ORDER BY line_no", (cid,)).fetchall()
            for l in lines:
                decisions[(cid, l["line_no"])] = {
                    "status": "void",
                    "denial_reason": None,
                    "deductible": Decimal("0.00"),
                    "copay": Decimal("0.00"),
                    "coinsurance": Decimal("0.00"),
                    "plan_pays": Decimal("0.00"),
                    "member_owes": Decimal("0.00")
                }
            continue

        # Otherwise, process the claim lines in line_no order
        lines = con.execute("SELECT * FROM claim_lines WHERE claim_id = ? ORDER BY line_no", (cid,)).fetchall()

        # Check late filing
        d_service = date.fromisoformat(sdate)
        d_sub = date.fromisoformat(subdate)
        late_filing = (d_sub - d_service).days > 90

        # Check not eligible
        eligible = is_eligible(mid, sdate)

        for l in lines:
            lno = l["line_no"]
            scode = l["service_code"]
            mod = l["modifier"]
            billed = money(l["billed_amount"])

            # Denial checks in order:
            denial_reason = None

            # 1. NOT_ELIGIBLE
            if not eligible:
                denial_reason = "NOT_ELIGIBLE"

            # 2. LATE_FILING
            elif late_filing:
                denial_reason = "LATE_FILING"

            # 3. DUPLICATE
            else:
                for app in approved_lines:
                    if (app["member_id"] == mid and
                        app["provider_id"] == pid and
                        app["service_code"] == scode and
                        app["service_date"] == sdate):
                        denial_reason = "DUPLICATE"
                        break

            # 4. BUNDLED
            if denial_reason is None:
                # Global period check:
                # payment for a procedure includes OV-NEW, OV-EST by same provider, same member
                # during procedure's global period:
                # SURG-ARTHRO: day before, day of, 90 days after (sdate - 90 <= visit <= sdate + 90? No, day before surgery, day of surgery, and 90 days after it:
                # [surg_date - 1 day, surg_date + 90 days])
                # INJ-JOINT, INFUSION: day of procedure [proc_date, proc_date]
                if scode in ("OV-NEW", "OV-EST"):
                    # Telehealth is never bundled (OV-TELE is not OV-NEW/OV-EST anyway)
                    # Check against all approved procedure lines
                    for app in approved_lines:
                        if app["member_id"] == mid and app["provider_id"] == pid:
                            p_date = date.fromisoformat(app["service_date"])
                            v_date = d_service
                            diff_days = (v_date - p_date).days

                            if app["service_code"] == "SURG-ARTHRO":
                                # Global period: day before (-1), day of (0), up to 90 days after (+90)
                                if -1 <= diff_days <= 90:
                                    # Check modifier
                                    # Modifier 57: releases visit on day before or day of major surgery
                                    if mod == "57" and diff_days in (-1, 0):
                                        pass # released
                                    else:
                                        denial_reason = "BUNDLED"
                                        break
                            elif app["service_code"] in ("INJ-JOINT", "INFUSION"):
                                # Global period: day of procedure (diff_days == 0)
                                if diff_days == 0:
                                    # Modifier 25: releases visit on same day as minor procedure
                                    if mod == "25":
                                        pass # released
                                    else:
                                        denial_reason = "BUNDLED"
                                        break

            # 5. NO_PRIOR_AUTH
            if denial_reason is None and pa_required[scode]:
                # Find matching approved PA
                matched_pa = None
                for pa in pa_definitions:
                    if (pa["member_id"] == mid and
                        pa["provider_id"] == pid and
                        pa["service_code"] == scode and
                        pa["start"] <= sdate <= pa["end"]):
                        if pa["limit"] is None or pa_used[pa["id"]] < pa["limit"]:
                            matched_pa = pa
                            break
                if matched_pa is None:
                    denial_reason = "NO_PRIOR_AUTH"
                else:
                    # will increment pa_used if approved!
                    pass

            # 6. BENEFIT_LIMIT
            if denial_reason is None:
                if scode == "PV-ANNUAL":
                    if annual_exam_count[mid] >= 1:
                        denial_reason = "BENEFIT_LIMIT"
                elif scode == "PT-SESSION":
                    if pt_count[mid] >= 12:
                        denial_reason = "BENEFIT_LIMIT"

            if denial_reason is not None:
                decisions[(cid, lno)] = {
                    "status": "denied",
                    "denial_reason": denial_reason,
                    "deductible": Decimal("0.00"),
                    "copay": Decimal("0.00"),
                    "coinsurance": Decimal("0.00"),
                    "plan_pays": Decimal("0.00"),
                    "member_owes": Decimal("0.00")
                }
            else:
                # LINE IS APPROVED!
                # Update PA usage
                if pa_required[scode]:
                    pa_used[matched_pa["id"]] += 1
                if scode == "PV-ANNUAL":
                    annual_exam_count[mid] += 1
                elif scode == "PT-SESSION":
                    pt_count[mid] += 1

                # Payment basis
                allowed = get_allowed_amount(scode, sdate)
                payment_basis = min(billed, allowed)

                # Cost sharing
                # Check member age for PV-MAMMO
                # Member age 40 or older on date of service -> $0 service
                # Under 40 -> diagnostic service (Deductible, then 20% coinsurance)
                is_zero_cost = False
                is_copay = False
                is_ded_coins = False
                coins_rate = Decimal("0.20")

                dob = date.fromisoformat(members[mid]["dob"])
                age = d_service.year - dob.year - ((d_service.month, d_service.day) < (dob.month, dob.day))

                if scode in ("PV-ANNUAL", "OV-TELE"):
                    is_zero_cost = True
                elif scode == "PV-MAMMO":
                    if age >= 40:
                        is_zero_cost = True
                    else:
                        is_ded_coins = True
                        coins_rate = Decimal("0.20")
                elif scode in ("OV-NEW", "OV-EST"):
                    is_copay = True
                elif scode in ("CT-ABD", "MRI-KNEE"):
                    is_ded_coins = True
                    coins_rate = Decimal("0.30")
                else: # LAB-PANEL, XRAY-CHEST, PT-SESSION, ER-VISIT, INJ-JOINT, SURG-ARTHRO, INFUSION
                    is_ded_coins = True
                    coins_rate = Decimal("0.20")

                # Remaining ded and oop
                fam_id = members[mid]["family_id"]
                rem_ded = max(Decimal("0.00"), Decimal("1000.00") - mem_ded[mid])
                rem_oop = max(Decimal("0.00"), Decimal("3000.00") - mem_oop[mid])
                if fam_id:
                    fam_rem_ded = max(Decimal("0.00"), Decimal("2000.00") - fam_ded[fam_id])
                    fam_rem_oop = max(Decimal("0.00"), Decimal("6000.00") - fam_oop[fam_id])
                    rem_ded = min(rem_ded, fam_rem_ded)
                    rem_oop = min(rem_oop, fam_rem_oop)

                ded_paid = Decimal("0.00")
                copay_paid = Decimal("0.00")
                coins_paid = Decimal("0.00")
                plan_paid = Decimal("0.00")

                if is_zero_cost:
                    ded_paid = Decimal("0.00")
                    copay_paid = Decimal("0.00")
                    coins_paid = Decimal("0.00")
                    plan_paid = payment_basis
                elif is_copay:
                    base_copay = Decimal("60.00") if providers[pid] == "specialist" else Decimal("30.00")
                    copay_paid = min(base_copay, payment_basis, rem_oop)
                    ded_paid = Decimal("0.00")
                    coins_paid = Decimal("0.00")
                    plan_paid = payment_basis - copay_paid
                elif is_ded_coins:
                    # 1. Deductible: smallest of (a) payment basis, (b) rem_ded, (c) rem_oop
                    ded_paid = min(payment_basis, rem_ded, rem_oop)
                    # 2. Coinsurance: on remaining payment basis after deductible
                    rem_basis = payment_basis - ded_paid
                    rem_oop_after_ded = rem_oop - ded_paid
                    tentative_coins = (rem_basis * coins_rate).quantize(CENT, rounding=ROUND_HALF_UP)
                    coins_paid = min(tentative_coins, rem_oop_after_ded)
                    # 3. Plan pays: payment_basis - ded - coins
                    plan_paid = payment_basis - ded_paid - coins_paid

                owes = ded_paid + copay_paid + coins_paid

                # Update accumulators
                mem_ded[mid] += ded_paid
                mem_oop[mid] += owes
                if fam_id:
                    fam_ded[fam_id] += ded_paid
                    fam_oop[fam_id] += owes

                # Save decision
                decisions[(cid, lno)] = {
                    "status": "approved",
                    "denial_reason": None,
                    "deductible": ded_paid,
                    "copay": copay_paid,
                    "coinsurance": coins_paid,
                    "plan_pays": plan_paid,
                    "member_owes": owes
                }

                approved_lines.append({
                    "claim_id": cid,
                    "line_no": lno,
                    "member_id": mid,
                    "provider_id": pid,
                    "service_date": sdate,
                    "service_code": scode,
                    "modifier": mod
                })

    return decisions

decisions = run_simulation()
print(f"Total simulated line decisions: {len(decisions)}")