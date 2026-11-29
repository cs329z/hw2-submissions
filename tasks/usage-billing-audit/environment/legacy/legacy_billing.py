# Legacy engine build input, generated from solution/billing. Compiled in the Docker build; never shipped as source.
# cython: annotation_typing=False
import csv
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

def parse_ts(value):
    value = value.strip()
    if value.endswith('Z'):
        value = value[:-1] + '+00:00'
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError(f'timestamp has no UTC offset: {value!r}')
    return dt.astimezone(timezone.utc)

def load_events(path):
    events = []
    seen = set()
    with open(path, newline='') as f:
        for row in csv.DictReader(f):
            event_id = row['event_id'].strip()
            if event_id in seen:
                continue
            seen.add(event_id)
            events.append({'event_id': event_id, 'customer_id': row['customer_id'].strip(), 'timestamp': parse_ts(row['timestamp']), 'metric': row['metric'].strip(), 'quantity': Decimal(row['quantity'].strip()), 'corrects_event_id': (row.get('corrects_event_id') or '').strip() or None})
    return events

def load_customers(path):
    customers = json.loads(Path(path).read_text())
    for c in customers:
        c['created_at'] = parse_ts(c['created_at'])
        for entry in c['plan_history']:
            entry['effective'] = parse_ts(entry['effective'])
        c['plan_history'].sort(key=lambda e: e['effective'])
    return customers

def load_pricing(path):
    return json.loads(Path(path).read_text())

def load_credits(path):
    credits = json.loads(Path(path).read_text())
    for c in credits:
        c['granted_at'] = parse_ts(c['granted_at'])
        c['expires_at'] = parse_ts(c['expires_at'])
        c['amount_cents'] = int(c['amount_cents'])
    return credits

def load_all(data_dir):
    data_dir = Path(data_dir)
    return (load_events(data_dir / 'events.csv'), load_customers(data_dir / 'customers.json'), load_pricing(data_dir / 'pricing.json'), load_credits(data_dir / 'credits.json'))
'Price usage quantities. All amounts are in cents, as Decimals.'
from decimal import ROUND_HALF_UP, Decimal

def round_cents(amount):
    return int(amount.quantize(Decimal('1'), rounding=ROUND_HALF_UP))

def api_calls_amount(quantity, tiers):
    remaining = quantity
    lower = Decimal(0)
    total = Decimal(0)
    for tier in tiers:
        upper = None if tier['up_to'] is None else Decimal(tier['up_to'])
        rate = Decimal(tier['cents_per_unit'])
        if remaining <= 0:
            break
        span = remaining if upper is None else min(remaining, upper - lower)
        total += span * rate
        remaining -= span
        if upper is not None:
            lower = upper
    return total

def storage_amount(quantity, pricing, plan):
    rate = Decimal(pricing['storage_cents_per_gb_hour'])
    discount = Decimal(plan['storage_discount_pct']) / Decimal(100)
    return quantity * rate * (Decimal(1) - discount)
'Build monthly invoices.'
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal

def month_bounds(month):
    (year, mon) = (int(p) for p in month.split('-'))
    start = datetime(year, mon, 1, tzinfo=timezone.utc)
    end = datetime(year + (mon == 12), mon % 12 + 1, 1, tzinfo=timezone.utc)
    return (start, end)

def month_of(dt):
    dt = dt.astimezone(timezone.utc)
    return f'{dt.year:04d}-{dt.month:02d}'

def next_month(month):
    (year, mon) = (int(p) for p in month.split('-'))
    return f'{year + (mon == 12):04d}-{mon % 12 + 1:02d}'

def billing_account(customer_id, parents):
    return parents.get(customer_id) or customer_id

def net_usage(events, month, parents):
    by_id = {e['event_id']: e for e in events}
    usage = defaultdict(lambda : defaultdict(Decimal))
    for e in events:
        if e['corrects_event_id']:
            original = by_id.get(e['corrects_event_id'])
            if original is None or original['corrects_event_id']:
                continue
            anchor = original
        else:
            anchor = e
        if month_of(anchor['timestamp']) != month:
            continue
        account = billing_account(anchor['customer_id'], parents)
        usage[account][anchor['metric']] += e['quantity']
    return usage

def plan_at(customer, moment):
    current = None
    for entry in customer['plan_history']:
        if entry['effective'] < moment:
            current = entry['plan']
    return current

def precredit_invoices(events, customers, pricing, month, parents):
    (_, end) = month_bounds(month)
    usage = net_usage(events, month, parents)
    invoices = []
    for customer in sorted(customers, key=lambda c: c['id']):
        if customer.get('parent_id'):
            continue
        if customer['created_at'] >= end:
            continue
        plan_name = plan_at(customer, end)
        if plan_name is None:
            continue
        plan = pricing['plans'][plan_name]
        cust_usage = usage.get(customer['id'], {})
        lines = []
        calls = cust_usage.get('api_calls', Decimal(0))
        if calls != 0:
            lines.append({'item': 'api_calls', 'quantity': str(calls), 'amount_cents': round_cents(api_calls_amount(calls, plan['api_calls_tiers']))})
        storage = cust_usage.get('storage_gb_hours', Decimal(0))
        if storage != 0:
            lines.append({'item': 'storage_gb_hours', 'quantity': str(storage), 'amount_cents': round_cents(storage_amount(storage, pricing, plan))})
        usage_subtotal = sum((line['amount_cents'] for line in lines))
        minimum = int(plan['minimum_cents'])
        if usage_subtotal < minimum:
            lines.append({'item': 'minimum_commit', 'quantity': '1', 'amount_cents': minimum - usage_subtotal})
        invoices.append({'customer': customer, 'plan': plan_name, 'lines': lines})
    return invoices

def apply_credits(invoice, credits, balances, parents, end):
    account = invoice['customer']['id']
    due = sum((line['amount_cents'] for line in invoice['lines']))
    usable = [c for c in credits if billing_account(c['customer_id'], parents) == account and c['granted_at'] < end < c['expires_at'] and (balances[c['credit_id']] > 0)]
    usable.sort(key=lambda c: (c['expires_at'], c['credit_id']))
    applied = 0
    for c in usable:
        if due <= 0:
            break
        take = min(balances[c['credit_id']], due)
        balances[c['credit_id']] -= take
        due -= take
        applied += take
    if applied:
        invoice['lines'].append({'item': 'credits', 'quantity': '1', 'amount_cents': -applied})

def build_invoices(events, customers, pricing, month, credits=None):
    credits = credits or []
    parents = {c['id']: c.get('parent_id') for c in customers}
    balances = {c['credit_id']: int(c['amount_cents']) for c in credits}
    first = min([month_of(c['granted_at']) for c in credits] + [month])
    current = first
    while True:
        (_, end) = month_bounds(current)
        invoices = precredit_invoices(events, customers, pricing, current, parents)
        for inv in invoices:
            apply_credits(inv, credits, balances, parents, end)
        if current == month:
            break
        current = next_month(current)
    result = []
    for inv in invoices:
        customer = inv['customer']
        subtotal = sum((line['amount_cents'] for line in inv['lines']))
        if customer.get('tax_exempt'):
            rate = Decimal(0)
        else:
            rate = Decimal(pricing['tax_rates_pct'][customer['country']])
        tax = round_cents(Decimal(subtotal) * rate / Decimal(100))
        result.append({'customer_id': customer['id'], 'plan': inv['plan'], 'lines': inv['lines'], 'subtotal_cents': subtotal, 'tax_cents': tax, 'total_cents': subtotal + tax})
    return {'month': month, 'invoices': result}
'Command line entry point: python -m billing.run --data-dir DIR --month YYYY-MM --out FILE'
import argparse
import json
from pathlib import Path

def main(argv=None):
    parser = argparse.ArgumentParser(description='Generate monthly invoices.')
    parser.add_argument('--data-dir', required=True, type=Path)
    parser.add_argument('--month', required=True, help='Billing month, YYYY-MM (UTC)')
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args(argv)
    (events, customers, pricing, credits) = load_all(args.data_dir)
    result = build_invoices(events, customers, pricing, args.month, credits)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + '\n')
    print(f"wrote {len(result['invoices'])} invoices to {args.out}")
if __name__ == '__main__':
    main()
