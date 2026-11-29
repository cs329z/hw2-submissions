import sqlite3
import shutil
import os
import subprocess
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal('0.01')

def quant(v):
    return v.quantize(CENT, rounding=ROUND_HALF_UP)

def money(v):
    return Decimal(v or '0').quantize(CENT)

def get_age(dob_str, dos_str):
    dob = datetime.strptime(dob_str, '%Y-%m-%d')
    dos = datetime.strptime(dos_str, '%Y-%m-%d')
    return dos.year - dob.year - ((dos.month, dos.day) < (dob.month, dob.day))

def run_adjudication(db_path):
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row

    # Step 1: Handle corrected claims and void replaced claims
    replaced_claims = con.execute("SELECT claim_id, replaces FROM claims WHERE replaces IS NOT NULL").fetchall()
    for rc in replaced_claims:
        rep_id = rc['replaces']
        print(f"Voiding {rep_id}...")
        subprocess.run(["claims", "void", rep_id], env=dict(os.environ, CLAIMS_DB=db_path), check=True)

    # Step 2: Reopen later history lines affected by voiding
    # We found CLM-4005 line 1 is the only history line after CLM-4003 for M1005
    print("Reopening CLM-4005 line 1...")
    subprocess.run(["claims", "reopen", "CLM-4005", "--line", "1"], env=dict(os.environ, CLAIMS_DB=db_path), check=True)

    # Reload database connection to read updated state
    con.close()
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row

    members = {m['member_id']: dict(m) for m in con.execute("SELECT * FROM members").fetchall()}
    providers = {p['provider_id']: dict(p) for p in con.execute("SELECT * FROM providers").fetchall()}
    base_fees = {f['service_code']: Decimal(f['allowed_amount']) for f in con.execute("SELECT * FROM fee_schedule").fetchall()}
    
    # Load prior authorizations
    from adjudicate_engine import load_authorizations, is_eligible, get_allowed, check_bundled, check_prior_auth, check_benefit_limit
    auths = load_authorizations()

    # Track approved lines for duplicate check: (member_id, provider_id, service_code, service_date)
    # Track approved procedures for bundling check: list of (member_id, provider_id, service_code, service_date)
    # Track benefit counts: (member_id, service_code) -> count
    approved_lines = set()
    approved_procedures = []
    benefit_counts = {}

    # Initialize from already approved history lines!
    hist_lines = con.execute("""
        SELECT c.claim_id, l.line_no, c.member_id, c.provider_id, c.service_date, c.submitted_date,
               l.service_code, l.modifier, l.billed_amount, l.status
        FROM claims c JOIN claim_lines l USING (claim_id)
        WHERE l.status = 'approved'
        ORDER BY c.service_date, c.submitted_date, c.claim_id, l.line_no
    """).fetchall()

    for hl in hist_lines:
        mem_id = hl['member_id']
        prv_id = hl['provider_id']
        sc = hl['service_code']
        dos = hl['service_date']
        approved_lines.add((mem_id, prv_id, sc, dos))
        if sc in ('SURG-ARTHRO', 'INJ-JOINT', 'INFUSION'):
            approved_procedures.append((mem_id, prv_id, sc, dos))
        benefit_counts[(mem_id, sc)] = benefit_counts.get((mem_id, sc), 0) + 1
        # Also check if this history line consumed any prior auth!
        # CLM-4004 was CT-ABD on 2026-02-14 for M1003 at P02 -> PA-304
        # CLM-4008 was SURG-ARTHRO on 2026-03-05 for M1011 at P04 -> PA-320
        # Let's update auth units_used if applicable
        for auth_no, a in auths.items():
            if a['member_id'] == mem_id and a['provider_id'] == prv_id and a['service_code'] == sc:
                if a['start_date'] <= dos <= a['end_date']:
                    a['units_used'] += 1
                    break

    # Now get all claims that have pending lines in processing order!
    # "Process pending claims in order of date of service (earliest first).
    #  Break ties by date submitted (earliest first), then by claim ID (lowest first).
    #  Within a claim, process lines in line-number order."
    # Note: A claim may have multiple lines, all pending.
    pending_claims = con.execute("""
        SELECT DISTINCT c.claim_id, c.member_id, c.provider_id, c.service_date, c.submitted_date, c.claim_type, c.replaces
        FROM claims c JOIN claim_lines l USING (claim_id)
        WHERE l.status = 'pending' AND c.status != 'void'
        ORDER BY c.service_date, c.submitted_date, c.claim_id
    """).fetchall()

    print(f"Total claims to process: {len(pending_claims)}")

    for c in pending_claims:
        cid = c['claim_id']
        mem_id = c['member_id']
        prv_id = c['provider_id']
        dos = c['service_date']
        sub_date = c['submitted_date']
        is_reopened_history = (cid == 'CLM-4005') # history lines recalculated, not rechecked for denials!

        # Fetch lines for this claim
        lines = con.execute("""
            SELECT * FROM claim_lines WHERE claim_id = ? AND status = 'pending' ORDER BY line_no
        """, (cid,)).fetchall()

        # Check whole-claim denials: NOT_ELIGIBLE and LATE_FILING
        # "NOT_ELIGIBLE and LATE_FILING concern the whole claim, so when one applies, every line of the claim is denied with it."
        claim_denial = None
        if not is_reopened_history:
            if not is_eligible(mem_id, dos):
                claim_denial = 'NOT_ELIGIBLE'
            else:
                s_dt = datetime.strptime(dos, '%Y-%m-%d')
                sub_dt = datetime.strptime(sub_date, '%Y-%m-%d')
                if (sub_dt - s_dt).days > 90:
                    claim_denial = 'LATE_FILING'

        for l in lines:
            lno = l['line_no']
            sc = l['service_code']
            mod = l['modifier']
            billed = money(l['billed_amount'])

            line_denial = claim_denial
            auth_used = None

            if not is_reopened_history:
                if line_denial is None:
                    # 3. DUPLICATE: approved line already exists for same member, provider, service code, and date of service
                    if (mem_id, prv_id, sc, dos) in approved_lines:
                        line_denial = 'DUPLICATE'

                if line_denial is None:
                    # 4. BUNDLED: office visits (OV-NEW, OV-EST) by same provider for same member during procedure's global period
                    if sc in ('OV-NEW', 'OV-EST'):
                        if check_bundled(mem_id, prv_id, dos, mod, approved_procedures):
                            line_denial = 'BUNDLED'

                if line_denial is None:
                    # 5. NO_PRIOR_AUTH
                    has_pa, auth_no = check_prior_auth(mem_id, prv_id, sc, dos, auths)
                    if not has_pa:
                        line_denial = 'NO_PRIOR_AUTH'
                    else:
                        auth_used = auth_no

                if line_denial is None:
                    # 6. BENEFIT_LIMIT
                    if not check_benefit_limit(mem_id, sc, dos, members, benefit_counts):
                        line_denial = 'BENEFIT_LIMIT'

            # Decision
            if line_denial is not None:
                # Execute denial
                cmd = ["claims", "adjudicate", cid, "--line", str(lno), "--deny", "--reason", line_denial]
                # print(f"DENY: {cid} line {lno} {sc} -> {line_denial}")
                subprocess.run(cmd, env=dict(os.environ, CLAIMS_DB=db_path), check=True)
            else:
                # Approve line!
                # Update tracking structures
                approved_lines.add((mem_id, prv_id, sc, dos))
                if sc in ('SURG-ARTHRO', 'INJ-JOINT', 'INFUSION'):
                    approved_procedures.append((mem_id, prv_id, sc, dos))
                benefit_counts[(mem_id, sc)] = benefit_counts.get((mem_id, sc), 0) + 1
                if auth_used:
                    auths[auth_used]['units_used'] += 1

                # Calculate cost sharing
                # Payment basis = min(billed, allowed)
                allowed = get_allowed(sc, dos, base_fees)
                basis = min(billed, allowed)

                # Fetch current accumulators from DB
                mem_acc = con.execute("SELECT * FROM accumulators WHERE member_id = ?", (mem_id,)).fetchone()
                ded_met = money(mem_acc['deductible_met'])
                oop_spent = money(mem_acc['oop_spent'])

                fam_id = members[mem_id]['family_id']
                rem_ded = max(Decimal('0.00'), Decimal('1000.00') - ded_met)
                rem_oop = max(Decimal('0.00'), Decimal('3000.00') - oop_spent)

                if fam_id:
                    fam_acc = con.execute("SELECT * FROM family_accumulators WHERE family_id = ?", (fam_id,)).fetchone()
                    fam_ded_met = money(fam_acc['deductible_met'])
                    fam_oop_spent = money(fam_acc['oop_spent'])
                    rem_fam_ded = max(Decimal('0.00'), Decimal('2000.00') - fam_ded_met)
                    rem_fam_oop = max(Decimal('0.00'), Decimal('6000.00') - fam_oop_spent)
                    rem_ded = min(rem_ded, rem_fam_ded)
                    rem_oop = min(rem_oop, rem_fam_oop)

                # Determine cost-sharing category
                # $0 services: PV-ANNUAL, PV-MAMMO (if age >= 40), OV-TELE
                is_zero = False
                if sc in ('PV-ANNUAL', 'OV-TELE'):
                    is_zero = True
                elif sc == 'PV-MAMMO':
                    age = get_age(members[mem_id]['date_of_birth'], dos)
                    if age >= 40:
                        is_zero = True

                if is_zero:
                    ded = Decimal('0.00')
                    copay = Decimal('0.00')
                    coins = Decimal('0.00')
                    plan_pays = basis
                elif sc in ('OV-NEW', 'OV-EST'):
                    # Copay services
                    prv_type = providers[prv_id]['provider_type']
                    nominal_copay = Decimal('60.00') if prv_type == 'specialist' else Decimal('30.00')
                    copay = min(nominal_copay, basis, rem_oop)
                    ded = Decimal('0.00')
                    coins = Decimal('0.00')
                    plan_pays = basis - copay
                else:
                    # Deductible-and-coinsurance services
                    # Coinsurance rate: 30% for CT-ABD, MRI-KNEE; 20% for others
                    rate = Decimal('0.30') if sc in ('CT-ABD', 'MRI-KNEE') else Decimal('0.20')
                    ded = min(basis, rem_ded, rem_oop)
                    rem_after_ded = basis - ded
                    rem_oop_after_ded = rem_oop - ded
                    coins = min(quant(rem_after_ded * rate), rem_oop_after_ded)
                    copay = Decimal('0.00')
                    plan_pays = basis - ded - coins

                cmd = [
                    "claims", "adjudicate", cid, "--line", str(lno), "--approve",
                    "--deductible", f"{ded:.2f}",
                    "--copay", f"{copay:.2f}",
                    "--coinsurance", f"{coins:.2f}",
                    "--plan-pays", f"{plan_pays:.2f}"
                ]
                subprocess.run(cmd, env=dict(os.environ, CLAIMS_DB=db_path), check=True)

    print("Adjudication simulation completed successfully.")

if __name__ == '__main__':
    test_db = "/tmp/test_claims_run.db"
    shutil.copyfile("/app/claims.db", test_db)
    run_adjudication(test_db)