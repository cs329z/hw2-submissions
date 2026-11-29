import sqlite3
import subprocess
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal('0.01')

def quant(d):
    return d.quantize(CENT, rounding=ROUND_HALF_UP)

def fmt(d):
    return f"{quant(d):.2f}"

def run_cmd(cmd_list):
    res = subprocess.run(cmd_list, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd_list)}\nStderr: {res.stderr}\nStdout: {res.stdout}")
    return res.stdout

def main():
    # Execute void on replaced claims
    print("Voiding replaced claims...")
    run_cmd(['claims', 'void', 'CLM-4003'])
    run_cmd(['claims', 'void', 'CLM-5008'])

    # Reopen CLM-4005 line 1
    print("Reopening CLM-4005 line 1...")
    run_cmd(['claims', 'reopen', 'CLM-4005', '--line', '1'])

    con = sqlite3.connect('/app/claims.db')
    con.row_factory = sqlite3.Row

    # Members, providers, fee schedule
    members = {r['member_id']: dict(r) for r in con.execute("SELECT * FROM members")}
    providers = {r['provider_id']: dict(r) for r in con.execute("SELECT * FROM providers")}
    fee_sched = {r['service_code']: {
        'cpt_code': r['cpt_code'],
        'allowed_amount': Decimal(r['allowed_amount']),
        'prior_auth_required': bool(r['prior_auth_required'])
    } for r in con.execute("SELECT * FROM fee_schedule")}

    plan = con.execute("SELECT * FROM plan").fetchone()
    MEMBER_DED_LIMIT = Decimal(plan['deductible'])
    FAMILY_DED_LIMIT = Decimal(plan['family_deductible'])
    MEMBER_OOP_LIMIT = Decimal(plan['oop_max'])
    FAMILY_OOP_LIMIT = Decimal(plan['family_oop_max'])

    def check_eligible(member_id, dos_str):
        dos = date.fromisoformat(dos_str)
        if member_id == 'M1012' and dos < date(2026, 3, 1):
            return False
        if member_id == 'M1005' and dos > date(2026, 5, 31):
            return False
        return True

    def check_timely_filing(dos_str, sub_str):
        dos = date.fromisoformat(dos_str)
        sub = date.fromisoformat(sub_str)
        return (sub - dos).days <= 90

    def get_allowed_amount(service_code, dos_str):
        dos = date.fromisoformat(dos_str)
        if dos >= date(2026, 7, 1):
            if service_code == 'MRI-KNEE':
                return Decimal('1100.00')
            elif service_code == 'PT-SESSION':
                return Decimal('120.00')
        return fee_sched[service_code]['allowed_amount']

    pa_usage = {'PA-303': 0, 'PA-321': 0}

    def check_prior_auth(member_id, prov_id, service_code, dos_str):
        dos = date.fromisoformat(dos_str)
        if not fee_sched[service_code]['prior_auth_required']:
            return True, None

        if service_code == 'SURG-ARTHRO':
            if member_id == 'M1001' and prov_id == 'P04' and date(2026, 4, 1) <= dos <= date(2026, 5, 31):
                return True, 'PA-301'
            if member_id == 'M1003' and prov_id == 'P04' and date(2026, 3, 15) <= dos <= date(2026, 5, 15):
                return True, 'PA-306'
            if member_id == 'M1011' and prov_id == 'P04' and date(2026, 2, 15) <= dos <= date(2026, 3, 31):
                return True, 'PA-320'
            return False, None

        elif service_code == 'CT-ABD':
            if member_id == 'M1001' and prov_id == 'P02' and date(2026, 5, 1) <= dos <= date(2026, 6, 30):
                return True, 'PA-302'
            if member_id == 'M1003' and prov_id == 'P02' and date(2026, 2, 1) <= dos <= date(2026, 2, 28):
                return True, 'PA-304'
            if member_id == 'M1007' and prov_id == 'P02' and date(2026, 6, 1) <= dos <= date(2026, 7, 31):
                return True, 'PA-340'
            if member_id == 'M1012' and prov_id == 'P02' and date(2026, 5, 1) <= dos <= date(2026, 5, 31):
                return True, 'PA-350'
            if member_id == 'M1009' and prov_id == 'P02' and date(2026, 8, 1) <= dos <= date(2026, 8, 31):
                return True, 'PA-330'
            return False, None

        elif service_code == 'MRI-KNEE':
            if member_id == 'M1004' and prov_id == 'P02' and date(2026, 3, 10) <= dos <= date(2026, 4, 9):
                return True, 'PA-310'
            if member_id == 'M1011' and prov_id == 'P02' and date(2026, 6, 1) <= dos <= date(2026, 8, 31):
                if pa_usage['PA-321'] < 1:
                    return True, 'PA-321'
                else:
                    return False, None
            return False, None

        elif service_code == 'INFUSION':
            if member_id == 'M1001' and prov_id == 'P08' and date(2026, 6, 1) <= dos <= date(2026, 12, 31):
                if pa_usage['PA-303'] < 2:
                    return True, 'PA-303'
                else:
                    return False, None
            return False, None

        return False, None

    # Helper to get current accumulators from DB
    def get_remaining_from_db(member_id):
        c = sqlite3.connect('/app/claims.db')
        c.row_factory = sqlite3.Row
        mem = members[member_id]
        acc = c.execute("SELECT * FROM accumulators WHERE member_id = ? AND plan_year = 2026", (member_id,)).fetchone()
        m_ded = MEMBER_DED_LIMIT - Decimal(acc['deductible_met'])
        m_oop = MEMBER_OOP_LIMIT - Decimal(acc['oop_spent'])
        rem_ded = max(Decimal('0.00'), m_ded)
        rem_oop = max(Decimal('0.00'), m_oop)

        if mem['family_id']:
            fam_id = mem['family_id']
            f_acc = c.execute("SELECT * FROM family_accumulators WHERE family_id = ? AND plan_year = 2026", (fam_id,)).fetchone()
            f_ded = FAMILY_DED_LIMIT - Decimal(f_acc['deductible_met'])
            f_oop = FAMILY_OOP_LIMIT - Decimal(f_acc['oop_spent'])
            rem_ded = max(Decimal('0.00'), min(rem_ded, f_ded))
            rem_oop = max(Decimal('0.00'), min(rem_oop, f_oop))
        c.close()
        return rem_ded, rem_oop

    # We get all pending lines ordered by (service_date, submitted_date, claim_id, line_no)
    # Note: As we process lines, we need approved lines history for duplicates, bundled, benefit limits.
    # We can query DB for approved lines!
    def get_approved_lines_from_db():
        c = sqlite3.connect('/app/claims.db')
        c.row_factory = sqlite3.Row
        rows = c.execute("""
            SELECT c.claim_id, c.member_id, c.provider_id, c.service_date, l.line_no, l.service_code, l.modifier
            FROM claims c JOIN claim_lines l USING (claim_id)
            WHERE l.status = 'approved'
        """).fetchall()
        c.close()
        return [dict(r) for r in rows]

    # Find pending claims
    pending_claims_raw = con.execute("""
        SELECT DISTINCT c.claim_id, c.member_id, c.provider_id, c.service_date, c.submitted_date, c.claim_type, c.replaces
        FROM claims c JOIN claim_lines l USING (claim_id)
        WHERE l.status = 'pending'
        ORDER BY c.service_date, c.submitted_date, c.claim_id
    """).fetchall()

    print(f"Number of claims with pending lines: {len(pending_claims_raw)}")

    for c in pending_claims_raw:
        cid = c['claim_id']
        mid = c['member_id']
        pid = c['provider_id']
        dos_str = c['service_date']
        dos = date.fromisoformat(dos_str)
        sub_str = c['submitted_date']

        lines = con.execute("SELECT * FROM claim_lines WHERE claim_id = ? AND status = 'pending' ORDER BY line_no", (cid,)).fetchall()
        is_readjudicated_history = (cid == 'CLM-4005')

        # 1. NOT_ELIGIBLE (claim-level)
        if not check_eligible(mid, dos_str) and not is_readjudicated_history:
            for l in lines:
                lno = l['line_no']
                print(f"Denying {cid} line {lno}: NOT_ELIGIBLE")
                run_cmd(['claims', 'adjudicate', cid, '--line', str(lno), '--deny', '--reason', 'NOT_ELIGIBLE'])
            continue

        # 2. LATE_FILING (claim-level)
        if not check_timely_filing(dos_str, sub_str) and not is_readjudicated_history:
            for l in lines:
                lno = l['line_no']
                print(f"Denying {cid} line {lno}: LATE_FILING")
                run_cmd(['claims', 'adjudicate', cid, '--line', str(lno), '--deny', '--reason', 'LATE_FILING'])
            continue

        # Line-by-line checks
        for l in lines:
            lno = l['line_no']
            scode = l['service_code']
            mod = l['modifier']
            billed = Decimal(l['billed_amount'])

            if not is_readjudicated_history:
                approved_lines = get_approved_lines_from_db()

                # 3. DUPLICATE
                dup = any(
                    al['member_id'] == mid and al['provider_id'] == pid and al['service_code'] == scode and al['service_date'] == dos_str
                    for al in approved_lines
                )
                if dup:
                    print(f"Denying {cid} line {lno}: DUPLICATE")
                    run_cmd(['claims', 'adjudicate', cid, '--line', str(lno), '--deny', '--reason', 'DUPLICATE'])
                    continue

                # 4. BUNDLED
                bundled = False
                if scode in ('OV-NEW', 'OV-EST'):
                    for al in approved_lines:
                        if al['member_id'] == mid and al['provider_id'] == pid:
                            al_dos = date.fromisoformat(al['service_date'])
                            if al['service_code'] == 'SURG-ARTHRO':
                                if al_dos - date.resolution <= dos <= al_dos + date.resolution * 90:
                                    if mod == '57' and (dos == al_dos or dos == al_dos - date.resolution):
                                        pass
                                    else:
                                        bundled = True
                                        break
                            elif al['service_code'] in ('INJ-JOINT', 'INFUSION'):
                                if al_dos == dos:
                                    if mod == '25':
                                        pass
                                    else:
                                        bundled = True
                                        break
                if bundled:
                    print(f"Denying {cid} line {lno}: BUNDLED")
                    run_cmd(['claims', 'adjudicate', cid, '--line', str(lno), '--deny', '--reason', 'BUNDLED'])
                    continue

                # 5. NO_PRIOR_AUTH
                pa_ok, pa_ref = check_prior_auth(mid, pid, scode, dos_str)
                if not pa_ok:
                    print(f"Denying {cid} line {lno}: NO_PRIOR_AUTH")
                    run_cmd(['claims', 'adjudicate', cid, '--line', str(lno), '--deny', '--reason', 'NO_PRIOR_AUTH'])
                    continue

                # 6. BENEFIT_LIMIT
                limit_exceeded = False
                if scode == 'PV-ANNUAL':
                    pv_count = sum(1 for al in approved_lines if al['member_id'] == mid and al['service_code'] == 'PV-ANNUAL')
                    if pv_count >= 1:
                        limit_exceeded = True
                elif scode == 'PT-SESSION':
                    pt_count = sum(1 for al in approved_lines if al['member_id'] == mid and al['service_code'] == 'PT-SESSION')
                    if pt_count >= 12:
                        limit_exceeded = True

                if limit_exceeded:
                    print(f"Denying {cid} line {lno}: BENEFIT_LIMIT")
                    run_cmd(['claims', 'adjudicate', cid, '--line', str(lno), '--deny', '--reason', 'BENEFIT_LIMIT'])
                    continue

            # If we reach here, line is APPROVED!
            if not is_readjudicated_history:
                _, pa_ref = check_prior_auth(mid, pid, scode, dos_str)
                if pa_ref in pa_usage:
                    pa_usage[pa_ref] += 1

            allowed = get_allowed_amount(scode, dos_str)
            payment_basis = min(billed, allowed)

            rem_ded, rem_oop = get_remaining_from_db(mid)

            dob = date.fromisoformat(members[mid]['date_of_birth'])
            age = dos.year - dob.year - ((dos.month, dos.day) < (dob.month, dob.day))

            is_zero_dollar = False
            if scode == 'OV-TELE':
                is_zero_dollar = True
            elif scode == 'PV-ANNUAL':
                is_zero_dollar = True
            elif scode == 'PV-MAMMO' and age >= 40:
                is_zero_dollar = True

            if is_zero_dollar:
                line_ded = Decimal('0.00')
                line_copay = Decimal('0.00')
                line_coins = Decimal('0.00')
                line_plan_pays = payment_basis
            elif scode in ('OV-NEW', 'OV-EST'):
                prov_type = providers[pid]['provider_type']
                nominal_copay = Decimal('60.00') if prov_type == 'specialist' else Decimal('30.00')
                line_ded = Decimal('0.00')
                line_copay = min(nominal_copay, payment_basis, rem_oop)
                line_coins = Decimal('0.00')
                line_plan_pays = payment_basis - line_copay
            else:
                rate = Decimal('0.30') if scode in ('CT-ABD', 'MRI-KNEE') else Decimal('0.20')
                line_ded = min(payment_basis, rem_ded, rem_oop)
                basis_after_ded = payment_basis - line_ded
                nominal_coins = quant(basis_after_ded * rate)
                rem_oop_after_ded = rem_oop - line_ded
                line_coins = min(nominal_coins, rem_oop_after_ded)
                line_copay = Decimal('0.00')
                line_plan_pays = payment_basis - line_ded - line_coins

            print(f"Approving {cid} line {lno}: ded={fmt(line_ded)}, copay={fmt(line_copay)}, coins={fmt(line_coins)}, plan_pays={fmt(line_plan_pays)}")
            run_cmd([
                'claims', 'adjudicate', cid, '--line', str(lno), '--approve',
                '--deductible', fmt(line_ded),
                '--copay', fmt(line_copay),
                '--coinsurance', fmt(line_coins),
                '--plan-pays', fmt(line_plan_pays)
            ])

    print("\nAdjudication complete!")

if __name__ == '__main__':
    main()