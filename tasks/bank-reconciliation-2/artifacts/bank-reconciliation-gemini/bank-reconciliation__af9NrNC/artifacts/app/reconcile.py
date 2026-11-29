#!/usr/bin/env python3
import sys
import os
import csv
import json
import glob
import re
import calendar
import datetime
from decimal import Decimal, ROUND_HALF_UP
from itertools import combinations
from collections import defaultdict

BANK_HOLIDAYS = {
    datetime.date(2026, 10, 12),
    datetime.date(2026, 11, 11),
    datetime.date(2026, 11, 26),
    datetime.date(2026, 12, 25),
}

def is_bank_business_day(d: datetime.date) -> bool:
    return d.weekday() < 5 and d not in BANK_HOLIDAYS

def next_bank_business_day(d: datetime.date) -> datetime.date:
    cur = d + datetime.timedelta(days=1)
    while not is_bank_business_day(cur):
        cur += datetime.timedelta(days=1)
    return cur

def get_spruce_rates(docs_dir: str = '/app/docs'):
    rates = [(datetime.date.min, Decimal('0.0265'))]
    if os.path.exists(docs_dir):
        for filepath in glob.glob(os.path.join(docs_dir, '*')):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                matches = re.finditer(
                    r'on or after\s+([A-Z][a-z]+ \d{1,2}, \d{4})[,\s]+(?:the (?:processing )?fee [^%]*?will be\s+)?([0-9.]+)%',
                    content
                )
                for m in matches:
                    date_str, pct_str = m.groups()
                    d = datetime.datetime.strptime(date_str, '%B %d, %Y').date()
                    r = Decimal(pct_str) / Decimal(100)
                    rates.append((d, r))
            except Exception:
                pass
    rates.sort(key=lambda x: x[0])
    return rates

def get_rate_for_date(d: datetime.date, rates) -> Decimal:
    current_rate = Decimal('0.0265')
    for eff_date, rate in rates:
        if d >= eff_date:
            current_rate = rate
    return current_rate

def parse_decimal(s: str) -> Decimal:
    if not s:
        return Decimal('0.00')
    return Decimal(s.replace(',', '').strip())

def ref_matches_bank_desc(ref: str, desc: str) -> bool:
    ref = ref.strip()
    if not ref:
        return False
    if ref.isdigit():
        pattern = r'(?<!\d)' + re.escape(ref) + r'(?!\d)'
        return bool(re.search(pattern, desc))
    parts = re.split(r'[-_\s]+', ref)
    pattern = r'\b' + r'[-_\s]?'.join(re.escape(p) for p in parts) + r'\b'
    if re.search(pattern, desc, re.IGNORECASE):
        return True
    norm_ref = re.sub(r'[^A-Za-z0-9]', '', ref).upper()
    tokens = [re.sub(r'[^A-Za-z0-9]', '', tok).upper() for tok in desc.split()]
    return norm_ref in tokens

def reconcile_month(month_folder: str):
    ledger_file = os.path.join(month_folder, 'ledger.csv')
    bank_file = os.path.join(month_folder, 'bank_statement.csv')
    prior_file = os.path.join(month_folder, 'prior_outstanding.json')
    output_file = os.path.join(month_folder, 'reconciliation.json')

    # Load prior outstanding
    with open(prior_file, 'r', encoding='utf-8') as f:
        prior_data = json.load(f)

    # Load ledger
    with open(ledger_file, 'r', encoding='utf-8') as f:
        ledger_rows = list(csv.DictReader(f))

    # Load bank statement
    with open(bank_file, 'r', encoding='utf-8') as f:
        bank_rows = list(csv.DictReader(f))

    # Determine month string
    # Try folder name first
    folder_basename = os.path.basename(os.path.normpath(month_folder))
    if re.match(r'^\d{4}-\d{2}$', folder_basename):
        month_str = folder_basename
    elif ledger_rows and 'date' in ledger_rows[0]:
        month_str = ledger_rows[0]['date'][:7]
    else:
        # Fallback to bank statement
        pdate = bank_rows[0]['Posting Date']
        parts = pdate.split('/')
        month_str = f"{parts[2]}-{int(parts[0]):02d}"

    year, month_num = map(int, month_str.split('-'))
    last_day_of_month = datetime.date(year, month_num, calendar.monthrange(year, month_num)[1])

    # 1. Bank closing balance
    last_bank_line = bank_rows[-1]
    bank_closing_balance = parse_decimal(last_bank_line['Balance'])

    # 2. Book closing balance: BALANCE FORWARD plus all ledger debits minus all ledger credits
    bf_row = ledger_rows[0]
    book_closing_balance = parse_decimal(bf_row['debit']) - parse_decimal(bf_row['credit'])
    for r in ledger_rows[1:]:
        if r['debit']:
            book_closing_balance += parse_decimal(r['debit'])
        if r['credit']:
            book_closing_balance -= parse_decimal(r['credit'])

    # 3. Find duplicates in ledger
    # "An entry with exactly the same date, reference, description and amount as an earlier entry in the same ledger is a duplicate (the earlier one is the real entry)."
    seen_ledger = {}
    duplicate_ledger_entries = []
    duplicate_entry_ids = set()
    duplicate_effect = Decimal('0.00')

    for r in ledger_rows[1:]:
        amt = parse_decimal(r['debit']) if r['debit'] else parse_decimal(r['credit'])
        key = (r['date'], r['reference'].strip(), r['description'].strip(), amt)
        if key in seen_ledger:
            duplicate_ledger_entries.append(r['entry_id'])
            duplicate_entry_ids.add(r['entry_id'])
            # "subtract a duplicate deposit, add back a duplicate payment"
            if r['debit']:
                duplicate_effect -= parse_decimal(r['debit'])
            else:
                duplicate_effect += parse_decimal(r['credit'])
        else:
            seen_ledger[key] = r

    # 4. Find voided checks
    # "An entry whose description starts with VOID check cancels the check with the same reference, whether that check was written this month or is listed in prior_outstanding.json. Neither the check nor its VOID entry is outstanding."
    void_entries = [r for r in ledger_rows[1:] if r['description'].strip().startswith('VOID check')]
    void_entry_ids = set(v['entry_id'] for v in void_entries)
    void_references = set(v['reference'].strip() for v in void_entries)

    # 5. Card sales & Spruce payouts
    rates = get_spruce_rates()
    all_card_sales = []
    # From prior
    for p in prior_data.get('deposits_in_transit', []):
        if p['reference'].startswith('CARD-'):
            d = datetime.date.fromisoformat(p['date'])
            all_card_sales.append({
                'entry_id': p['entry_id'],
                'date': d,
                'reference': p['reference'],
                'amount': parse_decimal(str(p['amount'])),
                'description': p['description']
            })
    # From ledger
    for r in ledger_rows[1:]:
        if r['entry_id'] in duplicate_entry_ids:
            continue
        if r['reference'].startswith('CARD-'):
            d = datetime.date.fromisoformat(r['date'])
            all_card_sales.append({
                'entry_id': r['entry_id'],
                'date': d,
                'reference': r['reference'],
                'amount': parse_decimal(r['debit']),
                'description': r['description']
            })

    # Group card sales by payout date
    card_sales_by_payout_date = defaultdict(list)
    for cs in all_card_sales:
        p_date = next_bank_business_day(cs['date'])
        card_sales_by_payout_date[p_date].append(cs)

    # Match Spruce bank lines
    matched_bank_txns = set()
    matched_entry_ids = set()
    total_card_fees = Decimal('0.00')

    for b in bank_rows:
        desc = b['Description']
        if 'SPRUCE' in desc.upper():
            b_date = datetime.datetime.strptime(b['Posting Date'], '%m/%d/%Y').date()
            b_amt = parse_decimal(b['Credit'])
            cs_group = card_sales_by_payout_date.get(b_date, [])
            if cs_group:
                gross = sum(c['amount'] for c in cs_group)
                rate = get_rate_for_date(b_date, rates)
                fee = (gross * rate).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
                net = gross - fee
                if net == b_amt:
                    matched_bank_txns.add(b['Txn ID'])
                    for c in cs_group:
                        matched_entry_ids.add(c['entry_id'])
                    total_card_fees += fee

    # 6. Checks and electronic payments (ACH)
    all_payments = []
    # From prior
    for p in prior_data.get('outstanding_checks', []):
        all_payments.append({
            'entry_id': p['entry_id'],
            'date': datetime.date.fromisoformat(p['date']),
            'reference': p['reference'],
            'amount': parse_decimal(str(p['amount'])),
            'description': p['description'],
            'is_check': bool(re.search(r'check', p['description'], re.IGNORECASE)) or p['reference'].isdigit()
        })
    # From ledger
    for r in ledger_rows[1:]:
        if r['entry_id'] in duplicate_entry_ids:
            continue
        if r['entry_id'] in void_entry_ids:
            continue
        if r['credit']:
            all_payments.append({
                'entry_id': r['entry_id'],
                'date': datetime.date.fromisoformat(r['date']),
                'reference': r['reference'],
                'amount': parse_decimal(r['credit']),
                'description': r['description'],
                'is_check': bool(re.search(r'check', r['description'], re.IGNORECASE)) or r['reference'].isdigit()
            })

    # Filter out voided checks
    active_payments = []
    for p in all_payments:
        if p['reference'] in void_references:
            continue
        active_payments.append(p)

    amount_mismatches = []
    mismatch_effect = Decimal('0.00')
    outstanding_checks = []
    stale_checks = []

    for p in active_payments:
        # Check if matched to a bank line
        matched_b = None
        for b in bank_rows:
            if b['Txn ID'] in matched_bank_txns:
                continue
            if b['Description'].startswith('RETURNED ITEM'):
                continue
            if ref_matches_bank_desc(p['reference'], b['Description']):
                matched_b = b
                break

        if matched_b is not None:
            matched_bank_txns.add(matched_b['Txn ID'])
            matched_entry_ids.add(p['entry_id'])
            # Check amounts
            b_amt = parse_decimal(matched_b['Debit']) if matched_b['Debit'] else -parse_decimal(matched_b['Credit'])
            if b_amt != p['amount']:
                amount_mismatches.append({
                    "entry_id": p['entry_id'],
                    "txn_id": matched_b['Txn ID']
                })
                # "money in counted positive, money out negative"
                # Recorded amount was money out: -p['amount']
                # Bank amount was money out: -b_amt
                # effect = bank amount - recorded amount = -b_amt - (-p['amount']) = p['amount'] - b_amt
                mismatch_effect += (-b_amt) - (-p['amount'])
        else:
            # Payment did not clear
            # Check if stale check
            # "A check of ours that has still not cleared (and has not been voided) on the last day of the month,
            # and was written more than 60 days before that day (61 days or more), is stale."
            days_old = (last_day_of_month - p['date']).days
            if p['is_check'] and days_old > 60:
                stale_checks.append(p['entry_id'])
            else:
                outstanding_checks.append(p['entry_id'])

    # 7. Customer deposits
    all_customer_deposits = []
    # From prior
    for p in prior_data.get('deposits_in_transit', []):
        if not p['reference'].startswith('CARD-'):
            all_customer_deposits.append({
                'entry_id': p['entry_id'],
                'date': datetime.date.fromisoformat(p['date']),
                'reference': p['reference'],
                'amount': parse_decimal(str(p['amount'])),
                'description': p['description']
            })
    # From ledger
    for r in ledger_rows[1:]:
        if r['entry_id'] in duplicate_entry_ids:
            continue
        if r['entry_id'] in void_entry_ids:
            continue
        if r['reference'].startswith('CARD-'):
            continue
        if r['debit']:
            all_customer_deposits.append({
                'entry_id': r['entry_id'],
                'date': datetime.date.fromisoformat(r['date']),
                'reference': r['reference'],
                'amount': parse_decimal(r['debit']),
                'description': r['description']
            })

    # Group customer deposits by ledger date
    cust_deposits_by_date = defaultdict(list)
    for cd in all_customer_deposits:
        cust_deposits_by_date[cd['date']].append(cd)

    # Bank deposit lines
    bank_deposit_lines = []
    for b in bank_rows:
        if b['Txn ID'] in matched_bank_txns:
            continue
        if b['Description'].startswith('RETURNED ITEM'):
            continue
        if 'DEPOSIT' in b['Description'].upper():
            bank_deposit_lines.append({
                'txn_id': b['Txn ID'],
                'date': datetime.datetime.strptime(b['Posting Date'], '%m/%d/%Y').date(),
                'amount': parse_decimal(b['Credit'])
            })

    # Generate candidate subsets of customer deposits for each bank deposit
    candidates_per_bank_dep = []
    for b in bank_deposit_lines:
        b_cands = []
        for delta in range(0, 4):
            ldate = b['date'] - datetime.timedelta(days=delta)
            items = cust_deposits_by_date.get(ldate, [])
            if not items:
                continue
            for r in range(1, len(items) + 1):
                for combo in combinations(items, r):
                    if sum(c['amount'] for c in combo) == b['amount']:
                        b_cands.append(frozenset(c['entry_id'] for c in combo))
        candidates_per_bank_dep.append(b_cands)

    # Exact cover search: find disjoint assignment of candidates to bank deposits
    num_b = len(bank_deposit_lines)
    chosen_solution = None

    def search_exact_match(idx, used_eids, current_assignment):
        nonlocal chosen_solution
        if idx == num_b:
            chosen_solution = list(current_assignment)
            return True
        for cand in candidates_per_bank_dep[idx]:
            if not (cand & used_eids):
                current_assignment.append(cand)
                if search_exact_match(idx + 1, used_eids | cand, current_assignment):
                    return True
                current_assignment.pop()
        return False

    search_exact_match(0, set(), [])

    if chosen_solution is not None:
        for idx, b in enumerate(bank_deposit_lines):
            matched_bank_txns.add(b['txn_id'])
            for eid in chosen_solution[idx]:
                matched_entry_ids.add(eid)

    # 8. Deposits in transit
    # Customer deposits + card sales not matched
    deposits_in_transit = []
    for cd in all_customer_deposits:
        if cd['entry_id'] not in matched_entry_ids:
            deposits_in_transit.append(cd['entry_id'])
    for cs in all_card_sales:
        if cs['entry_id'] not in matched_entry_ids:
            deposits_in_transit.append(cs['entry_id'])

    # 9. Unrecorded bank items
    unrecorded_bank_items = []
    unrecorded_bank_credits = Decimal('0.00')
    unrecorded_bank_debits = Decimal('0.00')

    for b in bank_rows:
        if b['Txn ID'] not in matched_bank_txns:
            unrecorded_bank_items.append(b['Txn ID'])
            if b['Credit']:
                unrecorded_bank_credits += parse_decimal(b['Credit'])
            if b['Debit']:
                unrecorded_bank_debits += parse_decimal(b['Debit'])

    # 10. Balances calculation
    # Build lookup of all entries by entry_id to calculate totals
    entries_amount_by_id = {}
    for p in prior_data.get('deposits_in_transit', []) + prior_data.get('outstanding_checks', []):
        entries_amount_by_id[p['entry_id']] = parse_decimal(str(p['amount']))
    for r in ledger_rows[1:]:
        amt = parse_decimal(r['debit']) if r['debit'] else parse_decimal(r['credit'])
        entries_amount_by_id[r['entry_id']] = amt

    dit_sum = sum(entries_amount_by_id[eid] for eid in deposits_in_transit)
    oc_sum = sum(entries_amount_by_id[eid] for eid in outstanding_checks)
    stale_sum = sum(entries_amount_by_id[eid] for eid in stale_checks)

    # adjusted_bank_balance = bank closing balance, plus deposits in transit, minus outstanding checks
    adjusted_bank_balance = bank_closing_balance + dit_sum - oc_sum

    # adjusted_book_balance = (book closing balance
    #                         + unrecorded bank credits
    #                         - unrecorded bank debits
    #                         - the effect of each duplicate
    #                         + mismatch effect
    #                         - card fees
    #                         + stale checks)
    adjusted_book_balance = (book_closing_balance
                             + unrecorded_bank_credits
                             - unrecorded_bank_debits
                             + duplicate_effect
                             + mismatch_effect
                             - total_card_fees
                             + stale_sum)

    difference = adjusted_bank_balance - adjusted_book_balance

    result = {
        "month": month_str,
        "bank_closing_balance": float(bank_closing_balance.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)),
        "book_closing_balance": float(book_closing_balance.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)),
        "deposits_in_transit": deposits_in_transit,
        "outstanding_checks": outstanding_checks,
        "stale_checks": stale_checks,
        "unrecorded_bank_items": unrecorded_bank_items,
        "duplicate_ledger_entries": duplicate_ledger_entries,
        "amount_mismatches": amount_mismatches,
        "card_fees": float(total_card_fees.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)),
        "adjusted_bank_balance": float(adjusted_bank_balance.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)),
        "adjusted_book_balance": float(adjusted_book_balance.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)),
        "difference": float(difference.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
    }

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2)

    return result

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python3 reconcile.py <month folder>")
        sys.exit(1)
    res = reconcile_month(sys.argv[1])
    print(f"Reconciliation completed for {res['month']}.")
    print(f"Difference: {res['difference']}")
