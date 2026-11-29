"""Price usage quantities. All amounts are in cents, as Decimals."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal


def round_cents(amount: Decimal) -> int:
    """Round a Decimal amount of cents to a whole cent, halves away from zero."""
    return int(amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def api_calls_amount(quantity: Decimal, tiers: list[dict]) -> Decimal:
    """Graduated tiers: each call is priced at the rate of the tier it falls in."""
    remaining = quantity
    lower = Decimal(0)
    total = Decimal(0)
    for tier in tiers:
        upper = None if tier["up_to"] is None else Decimal(tier["up_to"])
        rate = Decimal(tier["cents_per_unit"])
        if remaining <= 0:
            break
        span = remaining if upper is None else min(remaining, upper - lower)
        total += span * rate
        remaining -= span
        if upper is not None:
            lower = upper
    return total


def storage_amount(quantity: Decimal, pricing: dict, plan: dict) -> Decimal:
    rate = Decimal(pricing["storage_cents_per_gb_hour"])
    discount = Decimal(plan["storage_discount_pct"]) / Decimal(100)
    return quantity * rate * (Decimal(1) - discount)
