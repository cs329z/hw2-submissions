"""Build monthly invoices."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal

from .pricing import api_calls_amount, round_cents, storage_amount


def month_bounds(month: str) -> tuple[datetime, datetime]:
    """Return [start, end) of a YYYY-MM month in UTC."""
    year, mon = (int(p) for p in month.split("-"))
    start = datetime(year, mon, 1, tzinfo=timezone.utc)
    end = datetime(year + (mon == 12), mon % 12 + 1, 1, tzinfo=timezone.utc)
    return start, end


def month_of(dt: datetime) -> str:
    dt = dt.astimezone(timezone.utc)
    return f"{dt.year:04d}-{dt.month:02d}"


def next_month(month: str) -> str:
    year, mon = (int(p) for p in month.split("-"))
    return f"{year + (mon == 12):04d}-{mon % 12 + 1:02d}"


def billing_account(customer_id: str, parents: dict[str, str | None]) -> str:
    """Child accounts are billed on their parent's invoice."""
    return parents.get(customer_id) or customer_id


def net_usage(events: list[dict], month: str, parents: dict) -> dict[str, dict[str, Decimal]]:
    """Net quantity per billing account and metric for the month.

    A correction counts toward the month (and customer and metric) of the event
    it corrects. Corrections whose original event is not in the file are ignored.
    """
    by_id = {e["event_id"]: e for e in events}
    usage: dict[str, dict[str, Decimal]] = defaultdict(lambda: defaultdict(Decimal))
    for e in events:
        if e["corrects_event_id"]:
            original = by_id.get(e["corrects_event_id"])
            if original is None or original["corrects_event_id"]:
                continue
            anchor = original
        else:
            anchor = e
        if month_of(anchor["timestamp"]) != month:
            continue
        account = billing_account(anchor["customer_id"], parents)
        usage[account][anchor["metric"]] += e["quantity"]
    return usage


def plan_at(customer: dict, moment: datetime) -> str | None:
    """The plan in effect at `moment` (the end of the month)."""
    current = None
    for entry in customer["plan_history"]:
        if entry["effective"] < moment:
            current = entry["plan"]
    return current


def precredit_invoices(events, customers, pricing, month: str, parents) -> list[dict]:
    """Invoices for one month with usage and minimum commit lines, before credits and tax."""
    _, end = month_bounds(month)
    usage = net_usage(events, month, parents)
    invoices = []
    for customer in sorted(customers, key=lambda c: c["id"]):
        if customer.get("parent_id"):
            continue
        if customer["created_at"] >= end:
            continue
        plan_name = plan_at(customer, end)
        if plan_name is None:
            continue
        plan = pricing["plans"][plan_name]
        cust_usage = usage.get(customer["id"], {})

        lines = []
        calls = cust_usage.get("api_calls", Decimal(0))
        if calls != 0:
            lines.append({
                "item": "api_calls",
                "quantity": str(calls),
                "amount_cents": round_cents(api_calls_amount(calls, plan["api_calls_tiers"])),
            })
        storage = cust_usage.get("storage_gb_hours", Decimal(0))
        if storage != 0:
            lines.append({
                "item": "storage_gb_hours",
                "quantity": str(storage),
                "amount_cents": round_cents(storage_amount(storage, pricing, plan)),
            })

        usage_subtotal = sum(line["amount_cents"] for line in lines)
        minimum = int(plan["minimum_cents"])
        if usage_subtotal < minimum:
            lines.append({"item": "minimum_commit", "quantity": "1", "amount_cents": minimum - usage_subtotal})

        invoices.append({"customer": customer, "plan": plan_name, "lines": lines})
    return invoices


def apply_credits(invoice: dict, credits: list[dict], balances: dict[str, int], parents, end) -> None:
    """Apply usable credits to one invoice, oldest expiry first, and update balances."""
    account = invoice["customer"]["id"]
    due = sum(line["amount_cents"] for line in invoice["lines"])
    usable = [
        c for c in credits
        if billing_account(c["customer_id"], parents) == account
        and c["granted_at"] < end < c["expires_at"]
        and balances[c["credit_id"]] > 0
    ]
    usable.sort(key=lambda c: (c["expires_at"], c["credit_id"]))
    applied = 0
    for c in usable:
        if due <= 0:
            break
        take = min(balances[c["credit_id"]], due)
        balances[c["credit_id"]] -= take
        due -= take
        applied += take
    if applied:
        invoice["lines"].append({"item": "credits", "quantity": "1", "amount_cents": -applied})


def build_invoices(events, customers, pricing, month: str, credits: list[dict] | None = None) -> dict:
    credits = credits or []
    parents = {c["id"]: c.get("parent_id") for c in customers}
    balances = {c["credit_id"]: int(c["amount_cents"]) for c in credits}

    # Credit balances carry over, so bill every month from the first credit
    # grant up to the requested month, in order.
    first = min([month_of(c["granted_at"]) for c in credits] + [month])
    current = first
    while True:
        _, end = month_bounds(current)
        invoices = precredit_invoices(events, customers, pricing, current, parents)
        for inv in invoices:
            apply_credits(inv, credits, balances, parents, end)
        if current == month:
            break
        current = next_month(current)

    result = []
    for inv in invoices:
        customer = inv["customer"]
        subtotal = sum(line["amount_cents"] for line in inv["lines"])
        if customer.get("tax_exempt"):
            rate = Decimal(0)
        else:
            rate = Decimal(pricing["tax_rates_pct"][customer["country"]])
        tax = round_cents(Decimal(subtotal) * rate / Decimal(100))
        result.append({
            "customer_id": customer["id"],
            "plan": inv["plan"],
            "lines": inv["lines"],
            "subtotal_cents": subtotal,
            "tax_cents": tax,
            "total_cents": subtotal + tax,
        })
    return {"month": month, "invoices": result}
