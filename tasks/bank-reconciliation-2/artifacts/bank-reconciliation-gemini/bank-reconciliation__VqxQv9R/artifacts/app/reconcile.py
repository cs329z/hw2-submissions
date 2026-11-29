#!/usr/bin/env python3
"""
Monthly cash reconciliation for Cedar & Pine Outfitters.
Follows the rules in /app/POLICY.md and notices in /app/docs/.
"""

import sys
import os
import csv
import json
import re
import calendar
from pathlib import Path
from datetime import datetime, date, timedelta
from decimal import Decimal, ROUND_HALF_UP


def parse_date(d_str: str) -> date:
    d_str = d_str.strip()
    if '/' in d_str:
        return datetime.strptime(d_str, '%m/%d/%Y').date()
    else:
        return date.fromisoformat(d_str)


def parse_decimal(s: str) -> Decimal:
    if not s:
        return Decimal('0')
    return Decimal(s.replace(',', '').strip())


def get_bank_holidays(policy_path: Path, docs_path: Path) -> set:
    holidays = {
        date(2026, 10, 12),
        date(2026, 11, 11),
        date(2026, 11, 26),
        date(2026, 12, 25)
    }
    texts = []
    if policy_path.exists():
        with open(policy_path) as f:
            texts.append(f.read())
    if docs_path.exists():
        for p in docs_path.glob('*'):
            if p.is_file():
                with open(p) as f:
                    texts.append(f.read())
    for text in texts:
        m = re.search(r'bank holidays[:\s]+(.*?)\.', text, re.DOTALL)
        if m:
            for d_str in re.findall(r'\b\d{4}-\d{2}-\d{2}\b', m.group(1)):
                holidays.add(date.fromisoformat(d_str))
    return holidays


def get_card_fee_rates(policy_path: Path, docs_path: Path) -> list:
    rates = [(date(1970, 1, 1), Decimal('0.0265'))]
    texts = []
    if docs_path.exists():
        for p in docs_path.glob('*'):
            if p.is_file():
                with open(p) as f:
                    texts.append(f.read())
    for text in texts:
        matches = re.finditer(
            r'(?:on or after|effective|starting)\s+([A-Za-z]+ \d{1,2}, \d{4}|\d{4}-\d{2}-\d{2})',
            text,
            re.IGNORECASE
        )
        for m in matches:
            d_str = m.group(1)
            sub = text[m.end():m.end() + 150]
            pct_m = re.search(r'(\d+(?:\.\d+)?)\s*%', sub)
            if pct_m:
                pct_str = pct_m.group(1)
                try:
                    dt = datetime.strptime(d_str, '%B %d, %Y').date()
                except ValueError:
                    dt = datetime.fromisoformat(d_str)
                rates.append((dt, Decimal(pct_str) / Decimal(100)))
    rates.sort(key=lambda x: x[0])
    return rates


def get_rate_for_date(rates: list, d: date) -> Decimal:
    current_rate = rates[0][1]
    for eff_date, rate in rates:
        if eff_date <= d:
            current_rate = rate
        else:
            break
    return current_rate


def is_business_day(d: date, holidays: set) -> bool:
    return d.weekday() < 5 and d not in holidays


def next_bank_business_day(d: date, holidays: set) -> date:
    cur = d + timedelta(days=1)
    while not is_business_day(cur, holidays):
        cur += timedelta(days=1)
    return cur


def ref_matches_bank_desc(ref: str, desc: str) -> bool:
    ref = ref.strip()
    if not ref:
        return False
    # Exact token match
    p1 = r'(?<![A-Za-z0-9])' + re.escape(ref) + r'(?![A-Za-z0-9])'
    if re.search(p1, desc, re.IGNORECASE):
        return True
    # Flexible hyphen / whitespace match (e.g. ACH-2001 vs ACH2001 or ACH 2001)
    parts = re.split(r'[\s\-_]+', ref)
    if len(parts) > 1 and all(parts):
        flex_pat = r'(?<![A-Za-z0-9])' + r'[\s\-_]*'.join(re.escape(p) for p in parts) + r'(?![A-Za-z0-9])'
        if re.search(flex_pat, desc, re.IGNORECASE):
            return True
    return False


def find_combos(items: list, target: Decimal) -> list:
    """Find subsets of items summing to target."""
    results = []
    def helper(index, current_sum, current_ids):
        if current_sum == target:
            results.append(tuple(current_ids))
            return
        if current_sum > target or index >= len(items):
            return
        helper(index + 1, current_sum + items[index]['amount'], current_ids + [items[index]['entry_id']])
        helper(index + 1, current_sum, current_ids)
    helper(0, Decimal('0'), [])
    return results


def reconcile(month_folder_str: str):
    month_dir = Path(month_folder_str).resolve()
    ledger_path = month_dir / 'ledger.csv'
    bank_path = month_dir / 'bank_statement.csv'
    prior_path = month_dir / 'prior_outstanding.json'
    out_path = month_dir / 'reconciliation.json'

    if not ledger_path.exists():
        raise FileNotFoundError(f"Missing ledger: {ledger_path}")
    if not bank_path.exists():
        raise FileNotFoundError(f"Missing bank statement: {bank_path}")

    prior_data = {}
    if prior_path.exists():
        with open(prior_path) as f:
            prior_data = json.load(f)

    with open(ledger_path) as f:
        ledger_rows = list(csv.DictReader(f))
    with open(bank_path) as f:
        bank_rows = list(csv.DictReader(f))

    # Detect reconciliation month
    dates = [parse_date(r['date']) for r in ledger_rows if r.get('date')]
    month_counts = {}
    for d in dates:
        ym = f'{d.year:04d}-{d.month:02d}'
        month_counts[ym] = month_counts.get(ym, 0) + 1

    m_dir = re.search(r'\b\d{4}-\d{2}\b', month_dir.name)
    if m_dir:
        recon_month = m_dir.group(0)
    elif month_counts:
        recon_month = max(month_counts.keys(), key=lambda k: month_counts[k])
    else:
        recon_month = "unknown"

    year, month_num = map(int, recon_month.split('-'))
    last_day_of_month = date(year, month_num, calendar.monthrange(year, month_num)[1])

    # Load holidays and card fee rates
    policy_path = Path('/app/POLICY.md')
    docs_path = Path('/app/docs')
    holidays = get_bank_holidays(policy_path, docs_path)
    rates = get_card_fee_rates(policy_path, docs_path)

    # 1. Bank closing balance
    bank_closing_balance = parse_decimal(bank_rows[-1]['Balance'])

    # 2. Book closing balance
    bf_debit = parse_decimal(ledger_rows[0]['debit'])
    bf_credit = parse_decimal(ledger_rows[0]['credit'])
    opening_book_balance = bf_debit - bf_credit

    all_ledger_debits = sum(parse_decimal(r['debit']) for r in ledger_rows[1:])
    all_ledger_credits = sum(parse_decimal(r['credit']) for r in ledger_rows[1:])
    book_closing_balance = opening_book_balance + all_ledger_debits - all_ledger_credits

    # 3. Duplicate ledger entries
    seen = set()
    duplicate_entries = []
    non_duplicate_ledger = []
    for r in ledger_rows[1:]:
        key = (
            r['date'].strip(),
            r['reference'].strip(),
            r['description'].strip(),
            r['debit'].strip(),
            r['credit'].strip()
        )
        if key in seen:
            duplicate_entries.append(r)
        else:
            seen.add(key)
            non_duplicate_ledger.append(r)

    duplicate_ledger_entry_ids = [d['entry_id'] for d in duplicate_entries]
    # Effect of duplicates: debit added money, credit subtracted money
    duplicate_effect = sum(
        (parse_decimal(d['debit']) if d['debit'].strip() else -parse_decimal(d['credit']))
        for d in duplicate_entries
    )

    # 4. Voided checks
    voided_refs = set()
    void_entry_ids = set()
    for r in non_duplicate_ledger:
        if r['description'].strip().startswith('VOID check'):
            voided_refs.add(r['reference'].strip())
            void_entry_ids.add(r['entry_id'])

    # Track unmatched bank rows
    unmatched_bank_txns = set(r['Txn ID'] for r in bank_rows)

    # 5. Card sales
    card_entries = []
    for item in prior_data.get('deposits_in_transit', []):
        if item['reference'].startswith('CARD-'):
            card_entries.append({
                'entry_id': item['entry_id'],
                'date': parse_date(item['date']),
                'amount': Decimal(str(item['amount']))
            })
    for r in non_duplicate_ledger:
        if r['reference'].startswith('CARD-'):
            card_entries.append({
                'entry_id': r['entry_id'],
                'date': parse_date(r['date']),
                'amount': parse_decimal(r['debit'])
            })

    card_payouts = {}
    for ce in card_entries:
        pdate = next_bank_business_day(ce['date'], holidays)
        card_payouts.setdefault(pdate, []).append(ce)

    card_fees_total = Decimal('0')
    deposits_in_transit_ids = []

    for pdate, items in sorted(card_payouts.items()):
        gross = sum(x['amount'] for x in items)
        rate = get_rate_for_date(rates, pdate)
        fee = (gross * rate).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        net = gross - fee

        candidate_spruce = [
            b for b in bank_rows
            if b['Txn ID'] in unmatched_bank_txns
            and 'SPRUCE' in b['Description'].upper()
            and parse_decimal(b['Credit']) == net
        ]

        if candidate_spruce:
            matched_bank = min(
                candidate_spruce,
                key=lambda b: abs((parse_date(b['Posting Date']) - pdate).days)
            )
            unmatched_bank_txns.remove(matched_bank['Txn ID'])
            card_fees_total += fee
        else:
            for x in items:
                deposits_in_transit_ids.append(x['entry_id'])

    # 6. Customer deposits
    cust_deposits = []
    for item in prior_data.get('deposits_in_transit', []):
        if not item['reference'].startswith('CARD-'):
            cust_deposits.append({
                'entry_id': item['entry_id'],
                'date': parse_date(item['date']),
                'amount': Decimal(str(item['amount']))
            })
    for r in non_duplicate_ledger:
        if r['debit'].strip() and not r['reference'].startswith('CARD-') and r['entry_id'] not in void_entry_ids:
            cust_deposits.append({
                'entry_id': r['entry_id'],
                'date': parse_date(r['date']),
                'amount': parse_decimal(r['debit'])
            })

    bank_deposits = []
    for b in bank_rows:
        desc = b['Description']
        if 'DEPOSIT #' in desc.upper() and not desc.upper().startswith('RETURNED ITEM'):
            b_date = parse_date(b['Posting Date'])
            amt = parse_decimal(b['Credit'])
            bank_deposits.append({
                'txn_id': b['Txn ID'],
                'date': b_date,
                'amount': amt
            })

    deposits_by_date = {}
    for cd in cust_deposits:
        deposits_by_date.setdefault(cd['date'], []).append(cd)

    b_candidates = []
    for bd in bank_deposits:
        cands = []
        for d, items in deposits_by_date.items():
            diff = (bd['date'] - d).days
            if 0 <= diff <= 3:
                combos = find_combos(items, bd['amount'])
                for combo in combos:
                    cands.append(set(combo))
        b_candidates.append((bd['txn_id'], cands))

    b_candidates.sort(key=lambda x: len(x[1]))

    def search_cust(idx, used_ids):
        if idx == len(b_candidates):
            return {}
        txn_id, cands = b_candidates[idx]
        for cand in cands:
            if not (cand & used_ids):
                res = search_cust(idx + 1, used_ids | cand)
                if res is not None:
                    res[txn_id] = cand
                    return res
        return None

    solution = search_cust(0, set())
    if solution is not None:
        matched_cust_ids = set()
        for txn_id, cand in solution.items():
            unmatched_bank_txns.remove(txn_id)
            matched_cust_ids.update(cand)
        for cd in cust_deposits:
            if cd['entry_id'] not in matched_cust_ids:
                deposits_in_transit_ids.append(cd['entry_id'])

    # 7. Checks and electronic payments
    payments = []
    for item in prior_data.get('outstanding_checks', []):
        if item['reference'] not in voided_refs:
            payments.append({
                'entry_id': item['entry_id'],
                'date': parse_date(item['date']),
                'reference': item['reference'],
                'amount': Decimal(str(item['amount']))
            })
    for r in non_duplicate_ledger:
        if r['credit'].strip() and r['entry_id'] not in void_entry_ids and r['reference'] not in voided_refs:
            payments.append({
                'entry_id': r['entry_id'],
                'date': parse_date(r['date']),
                'reference': r['reference'],
                'amount': parse_decimal(r['credit'])
            })

    outstanding_checks_ids = []
    stale_checks_ids = []
    stale_checks_amount = Decimal('0')
    amount_mismatches = []
    mismatch_effect = Decimal('0')

    for p in payments:
        matched_bank = None
        for b in bank_rows:
            if b['Txn ID'] in unmatched_bank_txns and b['Debit'].strip():
                if ref_matches_bank_desc(p['reference'], b['Description']):
                    matched_bank = b
                    break
        if matched_bank:
            unmatched_bank_txns.remove(matched_bank['Txn ID'])
            b_amt = parse_decimal(matched_bank['Debit'])
            if b_amt != p['amount']:
                amount_mismatches.append({
                    'entry_id': p['entry_id'],
                    'txn_id': matched_bank['Txn ID']
                })
                # Recorded amount is money out (-p['amount']), bank is money out (-b_amt)
                mismatch_effect += (-b_amt) - (-p['amount'])
        else:
            days_old = (last_day_of_month - p['date']).days
            if days_old > 60:
                stale_checks_ids.append(p['entry_id'])
                stale_checks_amount += p['amount']
            else:
                outstanding_checks_ids.append(p['entry_id'])

    # 8. Unrecorded bank items
    unrecorded_bank_items_ids = sorted(list(unmatched_bank_txns))
    unrecorded_bank_credits = Decimal('0')
    unrecorded_bank_debits = Decimal('0')

    bank_dict = {b['Txn ID']: b for b in bank_rows}
    for txn_id in unrecorded_bank_items_ids:
        b = bank_dict[txn_id]
        if b['Credit'].strip():
            unrecorded_bank_credits += parse_decimal(b['Credit'])
        if b['Debit'].strip():
            unrecorded_bank_debits += parse_decimal(b['Debit'])

    # 9. Adjusted balances
    all_deposits_dict = {ce['entry_id']: ce['amount'] for ce in card_entries}
    all_deposits_dict.update({cd['entry_id']: cd['amount'] for cd in cust_deposits})
    deposits_in_transit_sum = sum(all_deposits_dict[eid] for eid in deposits_in_transit_ids)

    all_payments_dict = {p['entry_id']: p['amount'] for p in payments}
    outstanding_checks_sum = sum(all_payments_dict[eid] for eid in outstanding_checks_ids)

    adjusted_bank_balance = bank_closing_balance + deposits_in_transit_sum - outstanding_checks_sum

    adjusted_book_balance = (
        book_closing_balance
        + unrecorded_bank_credits
        - unrecorded_bank_debits
        - duplicate_effect
        + mismatch_effect
        - card_fees_total
        + stale_checks_amount
    )

    difference = adjusted_bank_balance - adjusted_book_balance

    result = {
        'month': recon_month,
        'bank_closing_balance': round(float(bank_closing_balance), 2),
        'book_closing_balance': round(float(book_closing_balance), 2),
        'deposits_in_transit': sorted(deposits_in_transit_ids),
        'outstanding_checks': sorted(outstanding_checks_ids),
        'stale_checks': sorted(stale_checks_ids),
        'unrecorded_bank_items': sorted(unrecorded_bank_items_ids),
        'duplicate_ledger_entries': sorted(duplicate_ledger_entry_ids),
        'amount_mismatches': sorted(amount_mismatches, key=lambda x: x['entry_id']),
        'card_fees': round(float(card_fees_total), 2),
        'adjusted_bank_balance': round(float(adjusted_bank_balance), 2),
        'adjusted_book_balance': round(float(adjusted_book_balance), 2),
        'difference': round(float(difference), 2)
    }

    with open(out_path, 'w') as f:
        json.dump(result, f, indent=2)

    return result


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python3 /app/reconcile.py <month folder>", file=sys.stderr)
        sys.exit(1)
    reconcile(sys.argv[1])
