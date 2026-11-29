# cython: binding=False, embedsignature=False, annotation_typing=False
#
# Source of the "legacy-billing" tool. It is compiled with Cython in a build
# stage of environment/Dockerfile and only the compiled module reaches the
# image. To behave like a stripped legacy binary, everything lives inside
# main(): there are no module-level helpers, annotations, docstrings or named
# constants for an agent to import, call or read out of the string table.
# Its behavior matches tests/reference.py (the verifier checks the port
# against that independent Decimal implementation).

import calendar
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo


def main(argv=None):
    import argparse

    scale = 10**6

    def scaled(text):
        whole, _, frac = text.partition(".")
        return int(whole) * scale + int((frac + "000000")[:6])

    def cents(numerator, denominator=1):
        return (2 * numerator * 100 // (scale * denominator) + 1) // 2

    def fmt(value):
        return "%d.%02d" % (value // 100, value % 100)

    def instant(ts):
        return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)

    def which_month(event, tz):
        when = instant(event["ts"]).astimezone(tz)
        y, m = when.year, when.month
        ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
        got = instant(event["received_at"]).astimezone(tz)
        if got >= datetime(ny, nm, 3, tzinfo=tz):
            return got.year, got.month
        return y, m

    parser = argparse.ArgumentParser(prog="legacy-billing")
    sub = parser.add_subparsers(dest="command", required=True)
    inv = sub.add_parser("invoice", help="print one customer's invoice as JSON")
    inv.add_argument("--data", type=Path, required=True)
    inv.add_argument("--customer", required=True)
    inv.add_argument("--period", required=True, help="YYYY-MM")
    args = parser.parse_args(argv)

    customers = {c["id"]: c for c in json.loads((args.data / "customers.json").read_text())}
    if args.customer not in customers:
        print("error: unknown customer %r" % args.customer, file=sys.stderr)
        return 2
    cust = customers[args.customer]
    plan = {p["name"]: p for p in json.loads((args.data / "plans.json").read_text())}[cust["plan"]]
    year, month = (int(x) for x in args.period.split("-"))
    tz = ZoneInfo(cust["timezone"])
    last_day = date.fromisoformat(cust["end_date"]) if cust.get("end_date") else None

    totals = dict.fromkeys(plan["meters"], 0)
    seen = set()
    for raw in (args.data / "events.jsonl").read_text().splitlines():
        if not raw.strip():
            continue
        event = json.loads(raw)
        if event["event_id"] in seen:
            continue
        seen.add(event["event_id"])
        if event["customer_id"] != args.customer or event["meter"] not in totals:
            continue
        if last_day is not None and instant(event["ts"]).astimezone(tz).date() > last_day:
            continue
        if which_month(event, tz) == (year, month):
            totals[event["meter"]] += event["units"]

    lines = []
    subtotal = 0
    for meter in sorted(totals):
        units = totals[meter]
        priced = 0
        amount = 0
        for tier in plan["meters"][meter]:
            top = units if tier["up_to"] is None else min(units, tier["up_to"])
            if top > priced:
                amount += (top - priced) * scaled(tier["unit_price"])
                priced = top
        c = cents(amount)
        subtotal += c
        lines.append({"meter": meter, "units": units, "amount": fmt(c)})

    ndays = calendar.monthrange(year, month)[1]
    first = date.fromisoformat(cust["start_date"])
    active = 0
    for d in range(1, ndays + 1):
        day = date(year, month, d)
        if first <= day and (last_day is None or day <= last_day):
            active += 1
    fee = scaled(plan["base_fee"])
    fee_c = cents(fee) if active == ndays else cents(fee * active, ndays)
    subtotal += fee_c
    tax_c = cents(subtotal * scaled(cust["tax_rate"]), 100)
    out = {"customer_id": args.customer, "period": args.period, "base_fee": fmt(fee_c),
           "lines": lines, "tax": fmt(tax_c), "total": fmt(subtotal + tax_c)}
    print(json.dumps(out, indent=2))
    return 0
