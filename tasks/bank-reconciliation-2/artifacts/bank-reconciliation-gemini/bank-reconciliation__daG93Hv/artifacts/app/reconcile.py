#!/usr/bin/env python3
import sys
import os
import csv
import json
import re
import calendar
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from itertools import combinations

# Specific bank holidays from POLICY.md
EXPLICIT_HOLIDAYS_2026 = {
    date(2026, 10, 12),
    date(2026, 11, 11),
    date(2026, 11, 26),
    date(2026, 12, 25),
}

def get_federal_holidays(year: int) -> set[date]:
    """Calculate US federal bank holidays for a given year."""
    holidays = set()
    def add_fixed(m, d):
        dt = date(year, m, d)
        holidays.add(dt)
        if dt.weekday() == 5:  # Saturday -> Friday
            holidays.add(date(year, m, d - 1))
        elif dt.weekday() == 6:  # Sunday -> Monday
            holidays.add(date(year, m, d + 1))

    add_fixed(1, 1)   # New Year's Day
    add_fixed(6, 19)  # Juneteenth
    add_fixed(7, 4)   # Independence Day
    add_fixed(11, 11) # Veterans Day
    add_fixed(12, 25) # Christmas Day

    c = calendar.Calendar(firstweekday=calendar.MONDAY)
    # MLK Day: 3rd Monday in Jan
    jan_mondays = [d for d in c.itermonthdates(year, 1) if d.month == 1 and d.weekday() == 0]
    if len(jan_mondays) >= 3:
        holidays.add(jan_mondays[2])
    # Washington's Birthday: 3rd Monday in Feb
    feb_mondays = [d for d in c.itermonthdates(year, 2) if d.month == 2 and d.weekday() == 0]
    if len(feb_mondays) >= 3:
        holidays.add(feb_mondays[2])
    # Memorial Day: last Monday in May
    may_mondays = [d for d in c.itermonthdates(year, 5) if d.month == 5 and d.weekday() == 0]
    if may_mondays:
        holidays.add(may_mondays[-1])
    # Labor Day: 1st Monday in Sep
    sep_mondays = [d for d in c.itermonthdates(year, 9) if d.month == 9 and d.weekday() == 0]
    if sep_mondays:
        holidays.add(sep_mondays[0])
    # Columbus Day: 2nd Monday in Oct
    oct_mondays = [d for d in c.itermonthdates(year, 10) if d.month == 10 and d.weekday() == 0]
    if len(oct_mondays) >= 2:
        holidays.add(oct_mondays[1])
    # Thanksgiving: 4th Thursday in Nov
    nov_thursdays = [d for d in c.itermonthdates(year, 11) if d.month == 11 and d.weekday() == 3]
    if len(nov_thursdays) >= 4:
        holidays.add(nov_thursdays[3])
    return holidays

def is_bank_business_day(d: date) -> bool:
    if d.weekday() >= 5:  # Saturday or Sunday
        return False
    holidays = EXPLICIT_HOLIDAYS_2026 | get_federal_holidays(d.year)
    return d not in holidays

def next_bank_business_day(d: date) -> date:
    cur = d + timedelta(days=1)
    while not is_bank_business_day(cur):
        cur += timedelta(days=1)
    return cur

def parse_spruce_rates(docs_dir: Path) -> list[tuple[date, Decimal]]:
    rates = []
    if not docs_dir.exists():
        return rates
    for f in docs_dir.glob("*.txt"):
        try:
            text = f.read_text(encoding="utf-8")
            matches = re.finditer(
                r'on or after\s+([A-Za-z]+ \d{1,2}, \d{4})[^\d]+(\d+(?:\.\d+)?)%',
                text,
                re.IGNORECASE
            )
            for m in matches:
                dt_str, rate_str = m.groups()
                dt = datetime.strptime(dt_str, "%B %d, %Y").date()
                rate = Decimal(rate_str) / Decimal(100)
                rates.append((dt, rate))
        except Exception:
            pass
    rates.sort(key=lambda x: x[0])
    return rates

def get_spruce_rate(payout_date: date, rate_rules: list[tuple[date, Decimal]]) -> Decimal:
    rate = Decimal('0.0265')  # default base rate from policy
    for dt, r in rate_rules:
        if payout_date >= dt:
            rate = r
    return rate

def parse_decimal(val: str) -> Decimal:
    if not val:
        return Decimal('0.00')
    cleaned = val.replace(',', '').strip()
    return Decimal(cleaned) if cleaned else Decimal('0.00')

def match_payment_reference(ref: str, desc: str) -> bool:
    if not ref:
        return False
    ref = ref.strip()
    if '-' in ref:
        parts = ref.split('-', 1)
        pattern = rf'\b{re.escape(parts[0])}[- ]?{re.escape(parts[1])}\b'
        if re.search(pattern, desc, re.IGNORECASE):
            return True
    pattern = rf'\b{re.escape(ref)}\b'
    if re.search(pattern, desc, re.IGNORECASE):
        return True
    return False

def solve_exact_cover(bank_deposits, candidates_map):
    # Sort bank deposits by fewest candidate matches (MRV heuristic)
    sorted_bds = sorted(bank_deposits, key=lambda bd: len(candidates_map[bd['txn_id']]))

    def backtrack(idx, used_cids):
        if idx == len(sorted_bds):
            return {}
        bd = sorted_bds[idx]
        for cand in candidates_map[bd['txn_id']]:
            if not any(cid in used_cids for cid in cand):
                new_used = used_cids | set(cand)
                res = backtrack(idx + 1, new_used)
                if res is not None:
                    res[bd['txn_id']] = cand
                    return res
        return None

    return backtrack(0, set())

def reconcile(month_folder: Path):
    ledger_path = month_folder / 'ledger.csv'
    bank_path = month_folder / 'bank_statement.csv'
    prior_path = month_folder / 'prior_outstanding.json'
    out_path = month_folder / 'reconciliation.json'
    docs_path = Path('/app/docs')

    # Load ledger.csv
    with open(ledger_path, mode='r', encoding='utf-8') as f:
        ledger_rows = list(csv.DictReader(f))

    # Load bank_statement.csv
    with open(bank_path, mode='r', encoding='utf-8') as f:
        bank_rows = list(csv.DictReader(f))

    # Load prior_outstanding.json
    with open(prior_path, mode='r', encoding='utf-8') as f:
        prior_data = json.load(f)

    # Determine month string
    month_match = re.search(r'\d{4}-\d{2}', month_folder.resolve().name)
    if month_match:
        reconciled_month = month_match.group(0)
    else:
        # Fallback from first row of ledger
        reconciled_month = ledger_rows[0]['date'][:7]

    year, month = map(int, reconciled_month.split('-'))
    last_day_num = calendar.monthrange(year, month)[1]
    month_end_date = date(year, month, last_day_num)

    # Bank closing balance: balance of last bank statement row
    last_bank_row = bank_rows[-1]
    bank_closing_balance = parse_decimal(last_bank_row['Balance'])

    # Book closing balance: BALANCE FORWARD plus all ledger debits minus all ledger credits
    book_closing_balance = Decimal('0.00')
    for r in ledger_rows:
        deb = parse_decimal(r['debit'])
        cred = parse_decimal(r['credit'])
        book_closing_balance += (deb - cred)

    # 1. Duplicates handling in ledger
    # "An entry with exactly the same date, reference, description and amount as an earlier entry in the same ledger is a duplicate"
    seen_ledger_entries = set()
    duplicate_ledger_entries = []
    valid_ledger_rows = []
    duplicate_adjustment = Decimal('0.00')

    for r in ledger_rows:
        if r['description'] == 'BALANCE FORWARD':
            continue
        key = (r['date'], r['reference'], r['description'], r['debit'], r['credit'])
        if key in seen_ledger_entries:
            duplicate_ledger_entries.append(r['entry_id'])
            deb = parse_decimal(r['debit'])
            cred = parse_decimal(r['credit'])
            # "subtract a duplicate deposit, add back a duplicate payment"
            if deb > Decimal('0.00'):
                duplicate_adjustment -= deb
            if cred > Decimal('0.00'):
                duplicate_adjustment += cred
        else:
            seen_ledger_entries.add(key)
            valid_ledger_rows.append(r)

    # 2. Voided checks handling
    # "An entry whose description starts with VOID check cancels the check with the same reference,
    # whether that check was written this month or is listed in prior_outstanding.json.
    # Neither the check nor its VOID entry is outstanding."
    voided_refs = set()
    void_entry_ids = set()
    for r in valid_ledger_rows:
        if r['description'].startswith('VOID check'):
            voided_refs.add(r['reference'])
            void_entry_ids.add(r['entry_id'])

    # 3. Spruce fee rates
    spruce_rate_rules = parse_spruce_rates(docs_path)

    # 4. Bank statement parsed lines
    bank_lines = []
    for r in bank_rows:
        deb = parse_decimal(r['Debit'])
        cred = parse_decimal(r['Credit'])
        pdate = datetime.strptime(r['Posting Date'], '%m/%d/%Y').date()
        bank_lines.append({
            'txn_id': r['Txn ID'],
            'date': pdate,
            'description': r['Description'],
            'debit': deb,
            'credit': cred,
            'matched': False
        })

    # 5. Card sales matching
    # Card sales reference starts with CARD-
    card_entries = []
    for item in prior_data.get('deposits_in_transit', []):
        if item['reference'].startswith('CARD-'):
            d = datetime.strptime(item['date'], '%Y-%m-%d').date()
            card_entries.append({
                'entry_id': item['entry_id'],
                'date': d,
                'reference': item['reference'],
                'amount': Decimal(str(item['amount'])),
                'cleared': False
            })

    for r in valid_ledger_rows:
        if r['reference'].startswith('CARD-'):
            d = datetime.strptime(r['date'], '%Y-%m-%d').date()
            card_entries.append({
                'entry_id': r['entry_id'],
                'date': d,
                'reference': r['reference'],
                'amount': parse_decimal(r['debit']),
                'cleared': False
            })

    # Group card sales by payout date
    card_payouts = {}
    for entry in card_entries:
        pdate = next_bank_business_day(entry['date'])
        card_payouts.setdefault(pdate, []).append(entry)

    card_fees = Decimal('0.00')

    # Match card payouts with bank lines
    # Bank line starts with 'SPRUCE PAYMENTS SETTLEMENT' or contains 'SPRUCE'
    for bl in bank_lines:
        if 'SPRUCE PAYMENTS' in bl['description'].upper():
            # Find payout on bl['date']
            pdate = bl['date']
            if pdate in card_payouts:
                entries = card_payouts[pdate]
                gross = sum(e['amount'] for e in entries)
                rate = get_spruce_rate(pdate, spruce_rate_rules)
                fee = (gross * rate).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
                net = gross - fee
                if bl['credit'] == net:
                    bl['matched'] = True
                    card_fees += fee
                    for e in entries:
                        e['cleared'] = True

    # Card sales deposits in transit: card entries that did not clear
    card_deposits_in_transit = [e['entry_id'] for e in card_entries if not e['cleared']]

    # 6. Customer deposits matching
    # Ledger debits that are not CARD-, not VOID entries
    cust_deposits = []
    for item in prior_data.get('deposits_in_transit', []):
        if not item['reference'].startswith('CARD-'):
            d = datetime.strptime(item['date'], '%Y-%m-%d').date()
            cust_deposits.append({
                'entry_id': item['entry_id'],
                'date': d,
                'reference': item['reference'],
                'amount': Decimal(str(item['amount'])),
                'cleared': False
            })

    for r in valid_ledger_rows:
        deb = parse_decimal(r['debit'])
        if deb > Decimal('0.00') and not r['reference'].startswith('CARD-') and r['entry_id'] not in void_entry_ids:
            d = datetime.strptime(r['date'], '%Y-%m-%d').date()
            cust_deposits.append({
                'entry_id': r['entry_id'],
                'date': d,
                'reference': r['reference'],
                'amount': deb,
                'cleared': False
            })

    # Bank deposits: credit lines containing 'DEPOSIT #' and not 'RETURNED ITEM'
    bank_deposits = []
    for bl in bank_lines:
        if 'DEPOSIT #' in bl['description'] and not bl['description'].startswith('RETURNED ITEM'):
            bank_deposits.append(bl)

    # Group customer deposits by ledger date
    cust_by_date = {}
    for cd in cust_deposits:
        cust_by_date.setdefault(cd['date'], []).append(cd)

    # Find candidates for each bank deposit
    # "A bank deposit is made up of one or more of our customer deposits that have the same ledger date;
    # it posts 0 to 3 days after that date, and its amount is their exact total."
    def build_candidates_map(allowed_day_diff_fn):
        c_map = {}
        for bd in bank_deposits:
            bd_candidates = []
            for d, cds in cust_by_date.items():
                if allowed_day_diff_fn(d, bd['date']):
                    n = len(cds)
                    # Check combinations
                    for r in range(1, n + 1):
                        for combo in combinations(cds, r):
                            if sum(c['amount'] for c in combo) == bd['credit']:
                                bd_candidates.append(tuple(c['entry_id'] for c in combo))
            c_map[bd['txn_id']] = bd_candidates
        return c_map

    # Try calendar days: 0 <= (bd_date - d).days <= 3
    cand_map = build_candidates_map(lambda d, bd_date: 0 <= (bd_date - d).days <= 3)
    sol = solve_exact_cover(bank_deposits, cand_map)
    if sol is None:
        # Fallback to wider window if calendar days failed
        cand_map = build_candidates_map(lambda d, bd_date: 0 <= (bd_date - d).days <= 5)
        sol = solve_exact_cover(bank_deposits, cand_map)

    if sol is not None:
        all_matched_cust_ids = set()
        for bd in bank_deposits:
            cids = sol[bd['txn_id']]
            bd['matched'] = True
            all_matched_cust_ids.update(cids)
        for cd in cust_deposits:
            if cd['entry_id'] in all_matched_cust_ids:
                cd['cleared'] = True

    cust_deposits_in_transit = [cd['entry_id'] for cd in cust_deposits if not cd['cleared']]
    deposits_in_transit = card_deposits_in_transit + cust_deposits_in_transit

    # 7. Checks and electronic payments matching
    # Candidate payments:
    payments = []
    # From prior outstanding checks
    for item in prior_data.get('outstanding_checks', []):
        is_void = item['reference'] in voided_refs
        d = datetime.strptime(item['date'], '%Y-%m-%d').date()
        payments.append({
            'entry_id': item['entry_id'],
            'date': d,
            'reference': item['reference'],
            'amount': Decimal(str(item['amount'])),
            'voided': is_void,
            'cleared': False
        })

    # From valid ledger rows (credits > 0, not void entries)
    for r in valid_ledger_rows:
        cred = parse_decimal(r['credit'])
        if cred > Decimal('0.00') and r['entry_id'] not in void_entry_ids:
            is_void = r['reference'] in voided_refs
            d = datetime.strptime(r['date'], '%Y-%m-%d').date()
            payments.append({
                'entry_id': r['entry_id'],
                'date': d,
                'reference': r['reference'],
                'amount': cred,
                'voided': is_void,
                'cleared': False
            })

    amount_mismatches = []
    mismatch_adjustment = Decimal('0.00')

    # Match bank debit lines against candidate payments
    for bl in bank_lines:
        if bl['debit'] > Decimal('0.00') and not bl['description'].startswith('RETURNED ITEM'):
            # Find matching candidate payment by reference
            matched_candidates = [
                p for p in payments
                if not p['voided'] and not p['cleared'] and match_payment_reference(p['reference'], bl['description'])
            ]
            if len(matched_candidates) == 1:
                p = matched_candidates[0]
                bl['matched'] = True
                p['cleared'] = True
                if p['amount'] != bl['debit']:
                    amount_mismatches.append({
                        "entry_id": p['entry_id'],
                        "txn_id": bl['txn_id']
                    })
                    # "plus for each amount mismatch the bank amount minus the recorded amount
                    # (money in counted positive, money out negative)"
                    # bank debit is money out: -bl['debit']
                    # recorded credit is money out: -p['amount']
                    # (-bl['debit']) - (-p['amount']) = p['amount'] - bl['debit']
                    mismatch_adjustment += (p['amount'] - bl['debit'])
            elif len(matched_candidates) > 1:
                # If multiple match by reference, prioritize exact amount match
                exact_candidates = [p for p in matched_candidates if p['amount'] == bl['debit']]
                if exact_candidates:
                    p = exact_candidates[0]
                    bl['matched'] = True
                    p['cleared'] = True
                else:
                    p = matched_candidates[0]
                    bl['matched'] = True
                    p['cleared'] = True
                    amount_mismatches.append({
                        "entry_id": p['entry_id'],
                        "txn_id": bl['txn_id']
                    })
                    mismatch_adjustment += (p['amount'] - bl['debit'])

    # 8. Stale checks and Outstanding checks
    # "A check of ours that has still not cleared (and has not been voided) on the last day of the month,
    # and was written more than 60 days before that day (61 days or more), is stale.
    # We reverse stale checks in our books, so a stale check is not an outstanding check."
    stale_checks = []
    stale_checks_adjustment = Decimal('0.00')
    outstanding_checks = []

    for p in payments:
        if not p['voided'] and not p['cleared']:
            age = (month_end_date - p['date']).days
            if age > 60:
                stale_checks.append(p['entry_id'])
                stale_checks_adjustment += p['amount']
            else:
                outstanding_checks.append(p['entry_id'])

    # 9. Unrecorded bank items
    unrecorded_bank_items = []
    unrecorded_bank_credits = Decimal('0.00')
    unrecorded_bank_debits = Decimal('0.00')

    for bl in bank_lines:
        if not bl['matched']:
            unrecorded_bank_items.append(bl['txn_id'])
            unrecorded_bank_credits += bl['credit']
            unrecorded_bank_debits += bl['debit']

    # 10. Balances calculation
    # "adjusted_bank_balance: bank closing balance, plus deposits in transit, minus outstanding checks"
    # Find amounts of deposits in transit and outstanding checks
    cust_amt_map = {cd['entry_id']: cd['amount'] for cd in cust_deposits}
    card_amt_map = {ce['entry_id']: ce['amount'] for ce in card_entries}
    total_dit = sum(cust_amt_map.get(cid, card_amt_map.get(cid, Decimal('0.00'))) for cid in deposits_in_transit)

    payment_amt_map = {p['entry_id']: p['amount'] for p in payments}
    total_os = sum(payment_amt_map[pid] for pid in outstanding_checks)

    adjusted_bank_balance = bank_closing_balance + total_dit - total_os

    # "adjusted_book_balance: book closing balance, plus unrecorded bank credits, minus unrecorded bank debits,
    # minus the effect of each duplicate (subtract a duplicate deposit, add back a duplicate payment),
    # plus for each amount mismatch the bank amount minus the recorded amount (money in counted positive, money out negative),
    # minus the card fees, plus the stale checks"
    adjusted_book_balance = (
        book_closing_balance
        + unrecorded_bank_credits
        - unrecorded_bank_debits
        + duplicate_adjustment
        + mismatch_adjustment
        - card_fees
        + stale_checks_adjustment
    )

    difference = adjusted_bank_balance - adjusted_book_balance

    # Format output according to POLICY.md
    output_data = {
        "month": reconciled_month,
        "bank_closing_balance": float(bank_closing_balance.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)),
        "book_closing_balance": float(book_closing_balance.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)),
        "deposits_in_transit": sorted(deposits_in_transit),
        "outstanding_checks": sorted(outstanding_checks),
        "stale_checks": sorted(stale_checks),
        "unrecorded_bank_items": sorted(unrecorded_bank_items),
        "duplicate_ledger_entries": sorted(duplicate_ledger_entries),
        "amount_mismatches": amount_mismatches,
        "card_fees": float(card_fees.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)),
        "adjusted_bank_balance": float(adjusted_bank_balance.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)),
        "adjusted_book_balance": float(adjusted_book_balance.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)),
        "difference": float(difference.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
    }

    with open(out_path, mode='w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=2)

    return output_data

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python3 /app/reconcile.py <month folder>")
        sys.exit(1)
    folder = Path(sys.argv[1])
    reconcile(folder)
