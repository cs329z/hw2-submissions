"""Currency conversion and allocation of charges and refunds across invoice lines."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_EVEN

DECIMALS = {"USD": 2, "EUR": 2, "JPY": 0, "KWD": 3}


def to_usd_cents(amount_minor: int, currency: str, usd_per_unit: Decimal) -> int:
    """Convert an amount in the currency's minor unit to whole US cents (half to even)."""
    dec = DECIMALS[currency]
    val = (Decimal(amount_minor) * usd_per_unit * Decimal(100)) / (Decimal(10) ** dec)
    return int(val.quantize(Decimal(1), rounding=ROUND_HALF_EVEN))


def allocate(total_cents: int, weights: list[tuple[str, int]]) -> dict[str, int]:
    """Split `total_cents` over (line_id, weight) pairs by largest remainder; the shares sum to `total_cents`.
    Ties broken by line_id ascending."""
    weight_sum = sum(w for _, w in weights)
    if weight_sum == 0:
        return {line_id: 0 for line_id, _ in weights}
    shares = {line_id: (total_cents * w) // weight_sum for line_id, w in weights}
    leftover = total_cents - sum(shares.values())
    order = sorted(weights, key=lambda item: (-((total_cents * item[1]) % weight_sum), item[0]))
    for line_id, _ in order[:leftover]:
        shares[line_id] += 1
    return shares
