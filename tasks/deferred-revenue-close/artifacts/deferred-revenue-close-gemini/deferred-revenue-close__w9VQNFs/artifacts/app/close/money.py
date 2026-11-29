"""Currency conversion and allocation of charges and refunds across invoice lines."""

from __future__ import annotations

from decimal import ROUND_HALF_EVEN, Decimal

DECIMALS = {
    "USD": 2,
    "EUR": 2,
    "JPY": 0,
    "KWD": 3,
}


def to_usd_cents(amount_minor: int, currency: str, usd_per_unit: Decimal) -> int:
    """Convert an amount in the currency's minor unit to whole US cents (half to even)."""
    dec = DECIMALS[currency]
    val = Decimal(amount_minor) / (Decimal(10) ** dec) * usd_per_unit * Decimal(100)
    return int(val.quantize(Decimal(1), rounding=ROUND_HALF_EVEN))


def allocate(total_cents: int, weights: list[tuple[str, int]]) -> dict[str, int]:
    """Split `total_cents` over (line_id, weight) pairs by largest remainder; the shares sum to `total_cents`."""
    weight_sum = sum(w for _, w in weights)
    floor_shares: dict[str, int] = {}
    remainders: dict[str, int] = {}
    for lid, w in weights:
        q, r = divmod(total_cents * w, weight_sum)
        floor_shares[lid] = q
        remainders[lid] = r

    leftover = total_cents - sum(floor_shares.values())
    sorted_lines = sorted(weights, key=lambda x: (-remainders[x[0]], x[0]))
    for lid, _ in sorted_lines[:leftover]:
        floor_shares[lid] += 1
    return floor_shares
