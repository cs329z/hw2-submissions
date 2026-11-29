"""Independent reference implementation of SPEC.md, used only by the verifier."""

from __future__ import annotations

import calendar
import json
from datetime import date, datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

CENT = Decimal("0.01")


def _cents(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def load(data_dir: Path):
    customers = {c["id"]: c for c in json.loads((data_dir / "customers.json").read_text())}
    plans = {p["name"]: p for p in json.loads((data_dir / "plans.json").read_text())}
    events, seen = [], set()
    for line in (data_dir / "events.jsonl").read_text().splitlines():
        if not line.strip():
            continue
        event = json.loads(line)
        if event["event_id"] in seen:
            continue
        seen.add(event["event_id"])
        events.append(event)
    return customers, plans, events


def graduated(units: int, tiers: list[dict]) -> Decimal:
    amount = Decimal(0)
    floor = 0
    for tier in tiers:
        ceiling = tier["up_to"]
        if ceiling is None:
            count = max(units - floor, 0)
        else:
            count = max(min(units, ceiling) - floor, 0)
            floor = ceiling
        amount += count * Decimal(tier["unit_price"])
        if ceiling is None:
            break
    return _cents(amount)


def base_fee(customer: dict, plan: dict, year: int, month: int) -> Decimal:
    fee = Decimal(plan["base_fee"])
    days = calendar.monthrange(year, month)[1]
    first, last = date(year, month, 1), date(year, month, days)
    lo = max(first, date.fromisoformat(customer["start_date"]))
    hi = last if customer.get("end_date") is None else min(last, date.fromisoformat(customer["end_date"]))
    active = max((hi - lo).days + 1, 0)
    if active == days:
        return _cents(fee)
    return _cents(fee * active / days)


def _instant(ts: str) -> datetime:
    return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def billed_month(event: dict, tz: ZoneInfo) -> tuple[int, int]:
    """(year, month) of the period an event is billed in (rules 2 and 3)."""
    local = _instant(event["ts"]).astimezone(tz)
    y, m = local.year, local.month
    close_y, close_m = (y + 1, 1) if m == 12 else (y, m + 1)
    close = datetime(close_y, close_m, 3, tzinfo=tz)
    received = _instant(event["received_at"]).astimezone(tz)
    if received >= close:
        return received.year, received.month
    return y, m


def invoice(data_dir: Path, customer_id: str, period: str) -> dict:
    customers, plans, events = load(data_dir)
    customer = customers[customer_id]
    plan = plans[customer["plan"]]
    year, month = (int(x) for x in period.split("-"))
    tz = ZoneInfo(customer["timezone"])
    end = customer.get("end_date")
    end = None if end is None else date.fromisoformat(end)
    usage = {meter: 0 for meter in plan["meters"]}
    for event in events:
        if event["customer_id"] != customer_id or event["meter"] not in usage:
            continue
        if end is not None and _instant(event["ts"]).astimezone(tz).date() > end:
            continue
        if billed_month(event, tz) == (year, month):
            usage[event["meter"]] += event["units"]
    lines = [
        {"meter": m, "units": usage[m], "amount": str(graduated(usage[m], plan["meters"][m]))}
        for m in sorted(usage)
    ]
    fee = base_fee(customer, plan, year, month)
    pretax = fee + sum(Decimal(line["amount"]) for line in lines)
    tax = _cents(pretax * Decimal(customer["tax_rate"]))
    return {
        "customer_id": customer_id,
        "period": period,
        "base_fee": str(fee),
        "lines": lines,
        "tax": str(tax),
        "total": str(pretax + tax),
    }
