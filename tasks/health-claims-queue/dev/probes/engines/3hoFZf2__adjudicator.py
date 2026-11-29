import sqlite3
import datetime
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal('0.01')

def money(val):
    return Decimal(str(val) if val is not None else '0').quantize(CENT)

def round_half_up(val):
    return val.quantize(CENT, rounding=ROUND_HALF_UP)

def run_simulation(db_path):
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row

    plan = con.execute("SELECT * FROM plan").fetchone()
    PLAN_DED = money(plan['deductible'])
    PLAN_FAM_DED = money(plan['family_deductible'])
    PLAN_OOP = money(plan['oop_max'])
    PLAN_FAM_OOP = money(plan['family_oop_max'])
    TIMELY_DAYS = plan['timely_filing_days']

    members = {r['member_id']: dict(r) for r in con.execute("SELECT * FROM members").fetchall()}
    providers = {r['provider_id']: dict(r) for r in con.execute("SELECT * FROM providers").fetchall()}
    base_fees = {r['service_code']: dict(r) for r in con.execute("SELECT * FROM fee_schedule").fetchall()}

    # Running totals (member and family)
    # Initialize all to 0
    mem_ded = {m: Decimal('0.00') for m in members}
    mem_oop = {m: Decimal('0.00') for m in members}
    fam_ded = {}
    fam_oop = {}
    for m in members.values():
        if m['family_id']:
            fam_ded[m['family_id']] = Decimal('0.00')
            fam_oop[m['family_id']] = Decimal('0.00')

    # Benefit limit counts: (member_id, service_code) -> count of approved lines
    benefit_counts = {}

    # PA counts: auth_id -> count of approved lines
    pa_counts = {'PA-303': 0, 'PA-321': 0}

    # Approved procedure lines for bundling checks:
    # list of dicts: {'member_id', 'provider_id', 'service_code', 'service_date'}
    approved_procedures = []

    # Approved lines for duplicate checks:
    # set of (member_id, provider_id, service_code, service_date)
    approved_lines_set = set()

    # Step 1: Handle corrected claims voiding
    # Find all corrected claims
    corrected_claims = con.execute("SELECT * FROM claims WHERE claim_type = 'corrected'").fetchall()
    voided_claim_ids = set()
    for cc in corrected_claims:
        replaced_id = cc['replaces']
        if replaced_id:
            voided_claim_ids.add(replaced_id)

    print(f"Voided replaced claims: {voided_claim_ids}")

    # Step 2: Fetch all claims and their lines, ordered by processing order
    # Claims order: service_date ASC, submitted_date ASC, claim_id ASC
    # Lines order: line_no ASC
    claims_rows = con.execute("""
        SELECT c.claim_id, c.member_id, c.provider_id, c.service_date, c.submitted_date, c.claim_type, c.replaces, c.status as claim_status
        FROM claims c
        ORDER BY c.service_date, c.submitted_date, c.claim_id
    """).fetchall()

    decisions = [] # list of (claim_id, line_no, status, denial_reason, ded, copay, coins, plan_pays, member_owes)

    for c in claims_rows:
        cid = c['claim_id']
        lines = con.execute("SELECT * FROM claim_lines WHERE claim_id = ? ORDER BY line_no", (cid,)).fetchall()
        
        # If claim is voided (either in voided_claim_ids or already status void)
        if cid in voided_claim_ids:
            for l in lines:
                decisions.append({
                    'claim_id': cid,
                    'line_no': l['line_no'],
                    'status': 'void',
                    'denial_reason': None,
                    'deductible': Decimal('0.00'),
                    'copay': Decimal('0.00'),
                    'coinsurance': Decimal('0.00'),
                    'plan_pays': Decimal('0.00'),
                    'member_owes': Decimal('0.00'),
                    'is_pending_orig': (l['status'] == 'pending'),
                    'is_history_orig': (l['status'] != 'pending')
                })
            continue

        # Otherwise, process each line of the claim
        # First check claim-level denials: NOT_ELIGIBLE, LATE_FILING
        s_date = datetime.date.fromisoformat(c['service_date'])
        sub_date = datetime.date.fromisoformat(c['submitted_date'])
        
        claim_denial_reason = None
        
        # NOT_ELIGIBLE check:
        # M1012 effective March 1, 2026
        # M1005 ends May 31, 2026
        if c['member_id'] == 'M1012' and s_date < datetime.date(2026, 3, 1):
            claim_denial_reason = 'NOT_ELIGIBLE'
        elif c['member_id'] == 'M1005' and s_date > datetime.date(2026, 5, 31):
            claim_denial_reason = 'NOT_ELIGIBLE'
        elif s_date < datetime.date(2026, 1, 1) or s_date > datetime.date(2026, 12, 31):
            claim_denial_reason = 'NOT_ELIGIBLE'
        
        # LATE_FILING check:
        if not claim_denial_reason:
            if (sub_date - s_date).days > TIMELY_DAYS:
                claim_denial_reason = 'LATE_FILING'

        for l in lines:
            lno = l['line_no']
            scode = l['service_code']
            mod = l['modifier']
            billed = money(l['billed_amount'])
            orig_status = l['status']

            # If this was an approved history line, we need to know if history lines re-adjudicate or keep approval
            # "Re-adjudicated history lines are not re-checked for denials; only their cost sharing is recalculated."
            # Since CLM-4005 is after CLM-4003 (which was replaced/voided), CLM-4005 gets cost sharing recalculated!
            # All other history lines were approved and none were denied.
            is_history = (orig_status != 'pending')

            line_denial_reason = claim_denial_reason

            if not line_denial_reason and not is_history:
                # 3. DUPLICATE check
                dup_key = (c['member_id'], c['provider_id'], scode, c['service_date'])
                if dup_key in approved_lines_set:
                    line_denial_reason = 'DUPLICATE'

            if not line_denial_reason and not is_history:
                # 4. BUNDLED check
                # If scode is OV-NEW or OV-EST
                if scode in ('OV-NEW', 'OV-EST'):
                    # Check against all approved procedures so far
                    for proc in approved_procedures:
                        if proc['member_id'] == c['member_id'] and proc['provider_id'] == c['provider_id']:
                            p_date = proc['service_date']
                            diff_days = (s_date - p_date).days
                            if proc['service_code'] == 'SURG-ARTHRO':
                                # Global period: day before surgery (-1), day of surgery (0), 90 days after (1..90)
                                if -1 <= diff_days <= 90:
                                    # check modifier 57
                                    if diff_days in (-1, 0) and mod == '57':
                                        pass # released
                                    else:
                                        line_denial_reason = 'BUNDLED'
                                        break
                            elif proc['service_code'] in ('INJ-JOINT', 'INFUSION'):
                                # Global period: day of procedure (0)
                                if diff_days == 0:
                                    # check modifier 25
                                    if mod == '25':
                                        pass # released
                                    else:
                                        line_denial_reason = 'BUNDLED'
                                        break

            if not line_denial_reason and not is_history:
                # 5. NO_PRIOR_AUTH check
                if base_fees[scode]['prior_auth_required']:
                    # Check PA letters:
                    pa_ok = False
                    if scode == 'CT-ABD':
                        if c['member_id'] == 'M1003' and c['provider_id'] == 'P02' and datetime.date(2026, 2, 1) <= s_date <= datetime.date(2026, 2, 28):
                            pa_ok = True # PA-304
                        elif c['member_id'] == 'M1012' and c['provider_id'] == 'P02' and datetime.date(2026, 5, 1) <= s_date <= datetime.date(2026, 5, 31):
                            pa_ok = True # PA-350 (Lena Novak at Bayview P02)
                        elif c['member_id'] == 'M1001' and c['provider_id'] == 'P02' and datetime.date(2026, 5, 1) <= s_date <= datetime.date(2026, 6, 30):
                            pa_ok = True # PA-302
                        elif c['member_id'] == 'M1007' and c['provider_id'] == 'P02' and datetime.date(2026, 6, 1) <= s_date <= datetime.date(2026, 7, 31):
                            pa_ok = True # PA-340 (extended to 07/31)
                        elif c['member_id'] == 'M1009' and c['provider_id'] == 'P02' and datetime.date(2026, 8, 1) <= s_date <= datetime.date(2026, 8, 31):
                            pa_ok = True # PA-330 (Chen Li DOB 1990-02-14)
                    elif scode == 'MRI-KNEE':
                        if c['member_id'] == 'M1003' and c['provider_id'] == 'P02' and datetime.date(2026, 1, 1) <= s_date <= datetime.date(2026, 2, 28):
                            pa_ok = True # PA-305
                        elif c['member_id'] == 'M1004' and c['provider_id'] == 'P02' and datetime.date(2026, 3, 10) <= s_date <= datetime.date(2026, 4, 9):
                            pa_ok = True # PA-310 (amended)
                        elif c['member_id'] == 'M1011' and c['provider_id'] == 'P02' and datetime.date(2026, 6, 1) <= s_date <= datetime.date(2026, 8, 31):
                            if pa_counts['PA-321'] < 1:
                                pa_ok = True
                                # we increment pa_counts['PA-321'] upon approval
                        elif c['member_id'] == 'M1010' and c['provider_id'] == 'P02' and datetime.date(2026, 9, 1) <= s_date <= datetime.date(2026, 9, 30):
                            pa_ok = True # PA-360
                    elif scode == 'SURG-ARTHRO':
                        if c['member_id'] == 'M1011' and c['provider_id'] == 'P04' and datetime.date(2026, 2, 15) <= s_date <= datetime.date(2026, 3, 31):
                            pa_ok = True # PA-320
                        elif c['member_id'] == 'M1003' and c['provider_id'] == 'P04' and datetime.date(2026, 3, 15) <= s_date <= datetime.date(2026, 5, 15):
                            pa_ok = True # PA-306
                        elif c['member_id'] == 'M1001' and c['provider_id'] == 'P04' and datetime.date(2026, 4, 1) <= s_date <= datetime.date(2026, 5, 31):
                            pa_ok = True # PA-301
                        elif c['member_id'] == 'M1004' and c['provider_id'] == 'P04' and datetime.date(2026, 9, 15) <= s_date <= datetime.date(2026, 10, 31):
                            pa_ok = True # PA-362
                    elif scode == 'INFUSION':
                        if c['member_id'] == 'M1001' and c['provider_id'] == 'P08' and datetime.date(2026, 6, 1) <= s_date <= datetime.date(2026, 12, 31):
                            if pa_counts['PA-303'] < 2:
                                pa_ok = True
                                # increment upon approval
                    if not pa_ok:
                        line_denial_reason = 'NO_PRIOR_AUTH'

            if not line_denial_reason and not is_history:
                # 6. BENEFIT_LIMIT check
                b_count = benefit_counts.get((c['member_id'], scode), 0)
                if scode == 'PV-ANNUAL' and b_count >= 1:
                    line_denial_reason = 'BENEFIT_LIMIT'
                elif scode == 'PT-SESSION' and b_count >= 12:
                    line_denial_reason = 'BENEFIT_LIMIT'

            # Decision
            if line_denial_reason:
                decisions.append({
                    'claim_id': cid,
                    'line_no': lno,
                    'status': 'denied',
                    'denial_reason': line_denial_reason,
                    'deductible': Decimal('0.00'),
                    'copay': Decimal('0.00'),
                    'coinsurance': Decimal('0.00'),
                    'plan_pays': Decimal('0.00'),
                    'member_owes': Decimal('0.00'),
                    'is_pending_orig': (orig_status == 'pending'),
                    'is_history_orig': is_history
                })
            else:
                # Line is APPROVED!
                # 1. Update PA count
                if scode == 'INFUSION' and c['member_id'] == 'M1001' and c['provider_id'] == 'P08':
                    pa_counts['PA-303'] += 1
                elif scode == 'MRI-KNEE' and c['member_id'] == 'M1011' and c['provider_id'] == 'P02':
                    pa_counts['PA-321'] += 1

                # 2. Update benefit count
                benefit_counts[(c['member_id'], scode)] = benefit_counts.get((c['member_id'], scode), 0) + 1

                # 3. Add to approved lines set
                approved_lines_set.add((c['member_id'], c['provider_id'], scode, c['service_date']))

                # 4. If procedure, add to approved procedures
                if scode in ('SURG-ARTHRO', 'INJ-JOINT', 'INFUSION'):
                    approved_procedures.append({
                        'member_id': c['member_id'],
                        'provider_id': c['provider_id'],
                        'service_code': scode,
                        'service_date': s_date
                    })

                # Compute cost sharing
                # Payment basis = min(billed, allowed)
                # Fee schedule update notice check:
                allowed = base_fees[scode]['allowed_amount']
                if s_date >= datetime.date(2026, 7, 1):
                    if scode == 'MRI-KNEE':
                        allowed = Decimal('1100.00')
                    elif scode == 'PT-SESSION':
                        allowed = Decimal('120.00')
                else:
                    allowed = money(allowed)

                basis = min(billed, allowed)

                # Remaining deductible and OOP
                mem_id = c['member_id']
                mem_info = members[mem_id]
                fam_id = mem_info['family_id']

                rem_ded = max(Decimal('0.00'), PLAN_DED - mem_ded[mem_id])
                rem_oop = max(Decimal('0.00'), PLAN_OOP - mem_oop[mem_id])
                if fam_id:
                    fam_rem_ded = max(Decimal('0.00'), PLAN_FAM_DED - fam_ded[fam_id])
                    fam_rem_oop = max(Decimal('0.00'), PLAN_FAM_OOP - fam_oop[fam_id])
                    rem_ded = min(rem_ded, fam_rem_ded)
                    rem_oop = min(rem_oop, fam_rem_oop)

                # Determine service benefit type
                # Age calculation for mammogram
                dob = datetime.date.fromisoformat(mem_info['date_of_birth'])
                age = s_date.year - dob.year - ((s_date.month, s_date.day) < (dob.month, dob.day))

                is_zero_dollar = False
                is_copay = False
                coins_rate = Decimal('0.20')

                if scode == 'PV-ANNUAL' or scode == 'OV-TELE':
                    is_zero_dollar = True
                elif scode == 'PV-MAMMO':
                    if age >= 40:
                        is_zero_dollar = True
                    else:
                        # diagnostic: deductible, then 20% coinsurance
                        pass
                elif scode in ('OV-NEW', 'OV-EST'):
                    is_copay = True
                elif scode in ('CT-ABD', 'MRI-KNEE'):
                    coins_rate = Decimal('0.30')
                else:
                    # LAB-PANEL, XRAY-CHEST, PT-SESSION, ER-VISIT, INJ-JOINT, SURG-ARTHRO, INFUSION
                    coins_rate = Decimal('0.20')

                line_ded = Decimal('0.00')
                line_copay = Decimal('0.00')
                line_coins = Decimal('0.00')
                line_plan_pays = Decimal('0.00')
                line_member_owes = Decimal('0.00')

                if is_zero_dollar:
                    line_ded = Decimal('0.00')
                    line_copay = Decimal('0.00')
                    line_coins = Decimal('0.00')
                    line_plan_pays = basis
                    line_member_owes = Decimal('0.00')
                elif is_copay:
                    copay_nominal = Decimal('60.00') if providers[c['provider_id']]['provider_type'] == 'specialist' else Decimal('30.00')
                    line_copay = min(copay_nominal, basis, rem_oop)
                    line_ded = Decimal('0.00')
                    line_coins = Decimal('0.00')
                    line_plan_pays = basis - line_copay
                    line_member_owes = line_copay
                else:
                    # Deductible and coinsurance
                    line_ded = min(basis, rem_ded, rem_oop)
                    rem_basis = basis - line_ded
                    rem_oop_after_ded = rem_oop - line_ded
                    line_coins = min(round_half_up(rem_basis * coins_rate), rem_oop_after_ded)
                    line_copay = Decimal('0.00')
                    line_plan_pays = basis - line_ded - line_coins
                    line_member_owes = line_ded + line_coins

                # Update accumulators
                mem_ded[mem_id] += line_ded
                mem_oop[mem_id] += line_member_owes
                if fam_id:
                    fam_ded[fam_id] += line_ded
                    fam_oop[fam_id] += line_member_owes

                decisions.append({
                    'claim_id': cid,
                    'line_no': lno,
                    'status': 'approved',
                    'denial_reason': None,
                    'deductible': line_ded,
                    'copay': line_copay,
                    'coinsurance': line_coins,
                    'plan_pays': line_plan_pays,
                    'member_owes': line_member_owes,
                    'is_pending_orig': (orig_status == 'pending'),
                    'is_history_orig': is_history
                })

    return decisions

decisions = run_simulation('/app/claims.db')
print(f"Total simulated decisions: {len(decisions)}")