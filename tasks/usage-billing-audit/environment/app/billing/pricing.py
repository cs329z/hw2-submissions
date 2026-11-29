"""Price usage quantities. Amounts are in cents."""

from __future__ import annotations


def round_cents(amount: float) -> int:
    return int(round(amount))


def api_calls_amount(quantity: float, tiers: list[dict]) -> float:
    """Find the tier the monthly quantity falls in and price the calls at that rate."""
    for tier in tiers:
        if tier["up_to"] is None or quantity <= tier["up_to"]:
            return quantity * float(tier["cents_per_unit"])
    raise ValueError("no tier matched")


def storage_amount(quantity: float, pricing: dict, plan: dict) -> float:
    rate = float(pricing["storage_cents_per_gb_hour"])
    discount = float(plan["storage_discount_pct"]) / 100
    return quantity * rate * (1 - discount)
