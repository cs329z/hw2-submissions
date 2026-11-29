#!/usr/bin/env python3
import sys
import os
import csv
import json
import re
import glob
import calendar
from datetime import datetime, date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from itertools import combinations

# Bank holidays defined in policy
BANK_HOLIDAYS = {
    date(2026, 10, 12),
    date(2026, 11, 11),
    date(2026, 11, 26),
    date(2026, 12, 25),
}

def is_bank_business_day(d):
    return d.weekday() < 5 and d not in BANK_HOLIDAYS

def next_bank_business_day(d):
    cur = d + timedelta(days=1)
    while not is_bank_business_day(cur):
        cur += timedelta(days=1)
    return cur

def parse_decimal(val_str):
    if not val_str or not val_str.strip():
        return Decimal('0.00')
    cleaned = val_str.replace(',', '').strip()
    return Decimal(cleaned)

def load_card_rates(docs_dir='/app/docs'):
    base_rate = Decimal('0.0265')  # Default policy rate
    rate_rules = []
    if os.path.exists(docs_dir):
        for p in glob.glob(os.path.join(docs_dir, '*')):
            try:
                with open(p, 'r', encoding='utf-8') as f:
                    text = f.read()
            except Exception:
                continue
            m_base = re.search(r'[Uu]ntil then,\s*your rate stays at\s*(\d+(?:\.\d+)?)%', text)
            if m_base:
                base_rate = Decimal(m_base.group(1)) / Decimal('100')
            for m in re.finditer(r'on or after\s+([A-Za-z]+\s+\d{1,2},\s+\d{4})[,\s]+the processing fee.*?(\d+(?:\.\d+)?)%', text, re.DOTALL | re.IGNORECASE):
                dt = datetime.strptime(m.group(1), '%B %d, %Y').date()
                r = Decimal(m.group(2)) / Decimal('100')
                rate_rules.append((dt, r))
    rate_rules.sort()
    return base_rate, rate_rules

def get_card_rate(payout_date, base_rate, rate_rules):
    rate = base_rate
    for dt, r in rate_rules:
        if payout_date >= dt:
            rate = r
    return rate

def clean_alphanumeric(text):
    return re.sub(r'[^A-Za-z0-9]', '', text).upper()

def reconcile(month_folder):
    month_folder = os.path.abspath(month_folder)
    
    # 1. Load files
    ledger_file = os.path.join(month_folder, 'ledger.csv')
    bank_file = os.path.join(month_folder, 'bank_statement.csv')
    prior_file = os.path.join(month_folder, 'prior_outstanding.json')
    
    if not os.path.exists(ledger_file) or not os.path.exists(bank_file):
        raise FileNotFoundError(f"Missing required CSV files in {month_folder}")
    
    with open(bank_file, 'r', encoding='utf-8') as f:
        bank_lines = list(csv.DictReader(f))
        
    with open(ledger_file, 'r', encoding='utf-8') as f:
        ledger_lines = list(csv.DictReader(f))
        
    prior_data = {}
    if os.path.exists(prior_file):
        with open(prior_file, 'r', encoding='utf-8') as f:
            prior_data = json.load(f)
            
    # Determine month string and month-end date
    folder_name = os.path.basename(os.path.normpath(month_folder))
    if re.match(r'^\d{4}-\d{2}$', folder_name):
        year_month = folder_name
    else:
        year_month = ledger_lines[0]['date'][:7]
        
    year, month = map(int, year_month.split('-'))
    _, last_day = calendar.monthrange(year, month)
    month_end_date = date(year, month, last_day)
    
    # 2. Bank closing balance
    bank_closing_balance = parse_decimal(bank_lines[-1]['Balance'])
    
    # 3. Book closing balance
    # First row is BALANCE FORWARD
    bal_fwd_debit = parse_decimal(ledger_lines[0]['debit'])
    bal_fwd_credit = parse_decimal(ledger_lines[0]['credit'])
    bal_forward = bal_fwd_debit - bal_fwd_credit
    
    total_debits = sum(parse_decimal(r['debit']) for r in ledger_lines[1:] if r['debit'])
    total_credits = sum(parse_decimal(r['credit']) for r in ledger_lines[1:] if r['credit'])
    book_closing_balance = bal_forward + total_debits - total_credits
    
    # 4. Find duplicate ledger entries
    # "An entry with exactly the same date, reference, description and amount as an earlier entry in the same ledger is a duplicate (the earlier one is the real entry)."
    seen_ledger = {}
    duplicate_ledger_entries = []
    real_ledger_lines = []
    for r in ledger_lines[1:]:
        debit_val = parse_decimal(r['debit'])
        credit_val = parse_decimal(r['credit'])
        key = (r['date'].strip(), r['reference'].strip(), r['description'].strip(), debit_val, credit_val)
        if key in seen_ledger:
            duplicate_ledger_entries.append(r['entry_id'])
        else:
            seen_ledger[key] = r
            real_ledger_lines.append(r)
            
    # 5. Voided checks
    # "An entry whose description starts with 'VOID check' cancels the check with the same reference,
    # whether that check was written this month or is listed in prior_outstanding.json.
    # Neither the check nor its VOID entry is outstanding."
    voided_references = set()
    active_ledger_lines = []
    for r in real_ledger_lines:
        if r['description'].strip().startswith('VOID check'):
            voided_references.add(r['reference'].strip())
        else:
            active_ledger_lines.append(r)
            
    # Filter out voided checks
    active_ledger_lines = [r for r in active_ledger_lines if r['reference'].strip() not in voided_references]
    
    prior_dit = prior_data.get('deposits_in_transit', [])
    prior_oc = [c for c in prior_data.get('outstanding_checks', []) if c['reference'].strip() not in voided_references]
    
    # 6. Separate entries into: Card sales, Customer deposits, Checks/Payments
    card_sales = []
    customer_deposits = []
    checks_payments = []
    
    for p in prior_dit:
        entry = {
            'entry_id': p['entry_id'],
            'date': date.fromisoformat(p['date']),
            'reference': p['reference'].strip(),
            'description': p['description'].strip(),
            'amount': parse_decimal(str(p['amount'])),
            'type': 'debit'
        }
        if p['reference'].strip().startswith('CARD-'):
            card_sales.append(entry)
        else:
            customer_deposits.append(entry)
            
    for p in prior_oc:
        checks_payments.append({
            'entry_id': p['entry_id'],
            'date': date.fromisoformat(p['date']),
            'reference': p['reference'].strip(),
            'description': p['description'].strip(),
            'amount': parse_decimal(str(p['amount'])),
            'type': 'credit'
        })
        
    for r in active_ledger_lines:
        is_debit = bool(r['debit'] and parse_decimal(r['debit']) > 0)
        amt = parse_decimal(r['debit']) if is_debit else parse_decimal(r['credit'])
        ref = r['reference'].strip()
        entry = {
            'entry_id': r['entry_id'],
            'date': date.fromisoformat(r['date']),
            'reference': ref,
            'description': r['description'].strip(),
            'amount': amt,
            'type': 'debit' if is_debit else 'credit'
        }
        if ref.startswith('CARD-'):
            card_sales.append(entry)
        elif is_debit and (ref.startswith('INV-') or 'Customer payment' in r['description']):
            customer_deposits.append(entry)
        else:
            checks_payments.append(entry)
            
    matched_entry_ids = set()
    matched_txn_ids = set()
    amount_mismatches = []
    card_fees = Decimal('0.00')
    
    # 7. Match Card sales
    base_rate, rate_rules = load_card_rates()
    payout_groups = {}
    for cs in card_sales:
        pdate = next_bank_business_day(cs['date'])
        payout_groups.setdefault(pdate, []).append(cs)
        
    for b in bank_lines:
        if 'SPRUCE PAYMENTS' in b['Description'].upper():
            pdate = datetime.strptime(b['Posting Date'], '%m/%d/%Y').date()
            b_amt = parse_decimal(b['Credit'])
            if pdate in payout_groups:
                entries = payout_groups[pdate]
                gross = sum(e['amount'] for e in entries)
                rate = get_card_rate(pdate, base_rate, rate_rules)
                fee = (gross * rate).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
                net = gross - fee
                if net == b_amt:
                    matched_txn_ids.add(b['Txn ID'])
                    card_fees += fee
                    for e in entries:
                        matched_entry_ids.add(e['entry_id'])
                        
    # 8. Match Checks and Electronic payments
    for b in bank_lines:
        if b['Txn ID'] in matched_txn_ids:
            continue
        b_words = [clean_alphanumeric(w) for w in b['Description'].split()]
        b_is_debit = bool(b['Debit'] and parse_decimal(b['Debit']) > 0)
        b_amt = parse_decimal(b['Debit']) if b_is_debit else parse_decimal(b['Credit'])
        
        for cp in checks_payments:
            if cp['entry_id'] in matched_entry_ids:
                continue
            if not cp['reference']:
                continue
            clean_ref = clean_alphanumeric(cp['reference'])
            if clean_ref in b_words:
                matched_txn_ids.add(b['Txn ID'])
                matched_entry_ids.add(cp['entry_id'])
                if cp['amount'] != b_amt:
                    amount_mismatches.append({
                        'entry_id': cp['entry_id'],
                        'txn_id': b['Txn ID']
                    })
                break
                
    # 9. Match Customer deposits
    # Bank deposit lines have 'DEPOSIT #' in description and do not start with 'RETURNED ITEM'
    bank_deposit_lines = [b for b in bank_lines if 'DEPOSIT #' in b['Description'].upper() and not b['Description'].strip().startswith('RETURNED ITEM')]
    
    unmatched_cust_deposits = [cd for cd in customer_deposits if cd['entry_id'] not in matched_entry_ids]
    cust_by_date = {}
    for cd in unmatched_cust_deposits:
        cust_by_date.setdefault(cd['date'], []).append(cd)
        
    bank_dep_candidates = {}
    for b in bank_deposit_lines:
        b_date = datetime.strptime(b['Posting Date'], '%m/%d/%Y').date()
        b_amt = parse_decimal(b['Credit'])
        cand_subsets = []
        for day_diff in range(0, 4):
            ld = b_date - timedelta(days=day_diff)
            if ld in cust_by_date:
                deposits_on_day = cust_by_date[ld]
                for r in range(1, len(deposits_on_day) + 1):
                    for subset in combinations(deposits_on_day, r):
                        if sum(s['amount'] for s in subset) == b_amt:
                            cand_subsets.append(tuple(s['entry_id'] for s in subset))
        bank_dep_candidates[b['Txn ID']] = cand_subsets

    # Backtracking exact disjoint matching
    def solve_deposits(idx, used_entries):
        if idx == len(bank_deposit_lines):
            return {}
        b = bank_deposit_lines[idx]
        cands = bank_dep_candidates[b['Txn ID']]
        for c in cands:
            if not any(e in used_entries for e in c):
                new_used = used_entries | set(c)
                res = solve_deposits(idx + 1, new_used)
                if res is not None:
                    res[b['Txn ID']] = c
                    return res
        return None

    dep_solution = solve_deposits(0, set())
    if dep_solution is not None:
        for txn_id, entry_tuple in dep_solution.items():
            matched_txn_ids.add(txn_id)
            for eid in entry_tuple:
                matched_entry_ids.add(eid)
                
    # 10. Open items at month end
    deposits_in_transit = []
    for cd in customer_deposits:
        if cd['entry_id'] not in matched_entry_ids:
            deposits_in_transit.append(cd['entry_id'])
    for cs in card_sales:
        if cs['entry_id'] not in matched_entry_ids:
            deposits_in_transit.append(cs['entry_id'])

    outstanding_checks = []
    stale_checks = []
    for cp in checks_payments:
        if cp['entry_id'] not in matched_entry_ids:
            days_old = (month_end_date - cp['date']).days
            if days_old >= 61:
                stale_checks.append(cp['entry_id'])
            else:
                outstanding_checks.append(cp['entry_id'])

    unrecorded_bank_items = []
    for b in bank_lines:
        if b['Txn ID'] not in matched_txn_ids:
            unrecorded_bank_items.append(b['Txn ID'])

    # 11. Balances calculation
    # Adjusted bank balance:
    # bank closing balance, plus deposits in transit, minus outstanding checks
    dit_entry_map = {e['entry_id']: e['amount'] for e in customer_deposits + card_sales}
    dit_sum = sum(dit_entry_map[eid] for eid in deposits_in_transit)

    oc_entry_map = {e['entry_id']: e['amount'] for e in checks_payments}
    oc_sum = sum(oc_entry_map[eid] for eid in outstanding_checks)

    adjusted_bank_balance = bank_closing_balance + dit_sum - oc_sum

    # Adjusted book balance:
    # book closing balance,
    # plus unrecorded bank credits,
    # minus unrecorded bank debits,
    # minus the effect of each duplicate (subtract a duplicate deposit, add back a duplicate payment),
    # plus for each amount mismatch the bank amount minus the recorded amount (money in counted positive, money out negative),
    # minus the card fees,
    # plus the stale checks
    bank_by_id = {b['Txn ID']: b for b in bank_lines}
    unrec_credits = sum(parse_decimal(bank_by_id[t]['Credit']) for t in unrecorded_bank_items if bank_by_id[t]['Credit'])
    unrec_debits = sum(parse_decimal(bank_by_id[t]['Debit']) for t in unrecorded_bank_items if bank_by_id[t]['Debit'])

    dup_effect = Decimal('0.00')
    ledger_by_id = {r['entry_id']: r for r in ledger_lines[1:]}
    for eid in duplicate_ledger_entries:
        r = ledger_by_id[eid]
        if r['debit'] and parse_decimal(r['debit']) > 0:
            dup_effect -= parse_decimal(r['debit'])
        else:
            dup_effect += parse_decimal(r['credit'])

    mismatch_effect = Decimal('0.00')
    all_cp_map = {e['entry_id']: e for e in checks_payments}
    for mm in amount_mismatches:
        eid = mm['entry_id']
        tid = mm['txn_id']
        b_row = bank_by_id[tid]
        if b_row['Debit'] and parse_decimal(b_row['Debit']) > 0:
            b_val = -parse_decimal(b_row['Debit'])
        else:
            b_val = parse_decimal(b_row['Credit'])
        
        cp = all_cp_map[eid]
        rec_val = cp['amount'] if cp['type'] == 'debit' else -cp['amount']
        mismatch_effect += (b_val - rec_val)

    stale_sum = sum(all_cp_map[eid]['amount'] for eid in stale_checks)

    adjusted_book_balance = (book_closing_balance
                             + unrec_credits
                             - unrec_debits
                             + dup_effect
                             + mismatch_effect
                             - card_fees
                             + stale_sum)

    difference = adjusted_bank_balance - adjusted_book_balance

    output = {
        "month": year_month,
        "bank_closing_balance": round(float(bank_closing_balance), 2),
        "book_closing_balance": round(float(book_closing_balance), 2),
        "deposits_in_transit": deposits_in_transit,
        "outstanding_checks": outstanding_checks,
        "stale_checks": stale_checks,
        "unrecorded_bank_items": unrecorded_bank_items,
        "duplicate_ledger_entries": duplicate_ledger_entries,
        "amount_mismatches": amount_mismatches,
        "card_fees": round(float(card_fees), 2),
        "adjusted_bank_balance": round(float(adjusted_bank_balance), 2),
        "adjusted_book_balance": round(float(adjusted_book_balance), 2),
        "difference": round(float(difference), 2)
    }

    out_path = os.path.join(month_folder, 'reconciliation.json')
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, indent=2)
    print(f"Reconciliation written to {out_path}")
    print(f"Difference: {difference}")

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python3 /app/reconcile.py <month folder>")
        sys.exit(1)
    reconcile(sys.argv[1])
