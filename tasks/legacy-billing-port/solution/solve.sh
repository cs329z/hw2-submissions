#!/bin/bash
# Reference port: a from-scratch, stdlib-only reimplementation of legacy-billing.
set -euo pipefail
mkdir -p /app/port
cat > /app/port/billing.py <<'PY'
"""Pure-Python port of legacy-billing.

Behavior, as established against the legacy tool:
- Retries share an event_id; the first occurrence in the file wins (its ts
  and received_at included).
- Usage belongs to the calendar month containing ts in the customer's zone,
  unless it was received at or after that month's close (local midnight
  starting day 3 of the next month); late usage goes to the month containing
  received_at. Usage dated after end_date is dropped.
- Graduated tiers; each meter line is rounded once, half-up, to cents.
- Base fee is prorated by active days / days in month (full if active all
  month), rounded half-up. Tax is rate * (fee + lines), rounded once, half-up.
Money is exact integer arithmetic in millionths of a dollar.
"""

from __future__ import annotations

import argparse
import calendar
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

MICRO = 10**6


def micro(text: str) -> int:
    whole, _, frac = text.partition(".")
    return int(whole) * MICRO + int((frac + "000000")[:6])


def round_cents(numerator: int, denominator: int = 1) -> int:
    """Round numerator/denominator micro-dollars to whole cents, half-up."""
    return (2 * numerator * 100 // (MICRO * denominator) + 1) // 2


def fmt(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"


def utc(ts: str) -> datetime:
    return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def billed_month(event: dict, tz: ZoneInfo) -> tuple[int, int]:
    happened = utc(event["ts"]).astimezone(tz)
    year, month = happened.year, happened.month
    nyear, nmonth = (year + 1, 1) if month == 12 else (year, month + 1)
    received = utc(event["received_at"]).astimezone(tz)
    if received >= datetime(nyear, nmonth, 3, tzinfo=tz):
        return received.year, received.month
    return year, month


def invoice(data: Path, customer_id: str, period: str) -> dict | None:
    customers = {c["id"]: c for c in json.loads((data / "customers.json").read_text())}
    if customer_id not in customers:
        return None
    customer = customers[customer_id]
    plan = {p["name"]: p for p in json.loads((data / "plans.json").read_text())}[customer["plan"]]
    year, month = map(int, period.split("-"))
    tz = ZoneInfo(customer["timezone"])
    end = date.fromisoformat(customer["end_date"]) if customer.get("end_date") else None

    usage = dict.fromkeys(plan["meters"], 0)
    seen = set()
    with open(data / "events.jsonl") as f:
        for raw in f:
            if not raw.strip():
                continue
            event = json.loads(raw)
            if event["event_id"] in seen:
                continue
            seen.add(event["event_id"])
            if event["customer_id"] != customer_id or event["meter"] not in usage:
                continue
            if end is not None and utc(event["ts"]).astimezone(tz).date() > end:
                continue
            if billed_month(event, tz) == (year, month):
                usage[event["meter"]] += event["units"]

    lines, pretax = [], 0
    for meter in sorted(usage):
        units, done, amount = usage[meter], 0, 0
        for tier in plan["meters"][meter]:
            upto = units if tier["up_to"] is None else min(units, tier["up_to"])
            if upto > done:
                amount += (upto - done) * micro(tier["unit_price"])
                done = upto
        cents = round_cents(amount)
        pretax += cents
        lines.append({"meter": meter, "units": units, "amount": fmt(cents)})

    days = calendar.monthrange(year, month)[1]
    start = date.fromisoformat(customer["start_date"])
    active = sum(1 for d in range(1, days + 1)
                 if start <= date(year, month, d) and (end is None or date(year, month, d) <= end))
    fee = micro(plan["base_fee"])
    fee_cents = round_cents(fee) if active == days else round_cents(fee * active, days)
    pretax += fee_cents
    tax_cents = round_cents(pretax * micro(customer["tax_rate"]), 100)
    return {"customer_id": customer_id, "period": period, "base_fee": fmt(fee_cents),
            "lines": lines, "tax": fmt(tax_cents), "total": fmt(pretax + tax_cents)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="billing")
    sub = parser.add_subparsers(dest="command", required=True)
    inv = sub.add_parser("invoice")
    inv.add_argument("--data", type=Path, required=True)
    inv.add_argument("--customer", required=True)
    inv.add_argument("--period", required=True)
    args = parser.parse_args(argv)
    result = invoice(args.data, args.customer, args.period)
    if result is None:
        print(f"error: unknown customer {args.customer!r}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
PY
