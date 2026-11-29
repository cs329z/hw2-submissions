"""Build monthly invoices."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime

from .pricing import api_calls_amount, round_cents, storage_amount


def month_bounds(month: str) -> tuple[datetime, datetime]:
    year, mon = (int(p) for p in month.split("-"))
    start = datetime(year, mon, 1)
    end = datetime(year + (mon == 12), mon % 12 + 1, 1)
    return start, end


def net_usage(events: list[dict], month: str) -> dict:
    start, end = month_bounds(month)
    usage = defaultdict(lambda: defaultdict(float))
    for e in events:
        if start <= e["timestamp"] < end:
            usage[e["customer_id"]][e["metric"]] += e["quantity"]
    return usage


def build_invoices(events, customers, pricing, month: str) -> dict:
    start, end = month_bounds(month)
    usage = net_usage(events, month)
    invoices = []
    for customer in sorted(customers, key=lambda c: c["id"]):
        if customer["created_at"] >= end:
            continue
        plan_name = customer["plan_history"][-1]["plan"]
        plan = pricing["plans"][plan_name]
        cust_usage = usage.get(customer["id"], {})

        lines = []
        calls = cust_usage.get("api_calls", 0)
        if calls:
            lines.append(
                {
                    "item": "api_calls",
                    "quantity": str(int(calls)),
                    "amount_cents": round_cents(api_calls_amount(calls, plan["api_calls_tiers"])),
                }
            )
        storage = cust_usage.get("storage_gb_hours", 0)
        if storage:
            lines.append(
                {
                    "item": "storage_gb_hours",
                    "quantity": str(round(storage, 2)),
                    "amount_cents": round_cents(storage_amount(storage, pricing, plan)),
                }
            )

        usage_subtotal = sum(line["amount_cents"] for line in lines)
        minimum = plan["minimum_cents"]
        if usage_subtotal < minimum:
            lines.append(
                {"item": "minimum_commit", "quantity": "1", "amount_cents": minimum - usage_subtotal}
            )

        subtotal = sum(line["amount_cents"] for line in lines)
        rate = float(pricing["tax_rates_pct"][customer["country"]])
        tax = round_cents(subtotal * rate / 100)

        invoices.append(
            {
                "customer_id": customer["id"],
                "plan": plan_name,
                "lines": lines,
                "subtotal_cents": subtotal,
                "tax_cents": tax,
                "total_cents": subtotal + tax,
            }
        )
    return {"month": month, "invoices": invoices}
