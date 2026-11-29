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
    val = (Decimal(amount_minor) / Decimal(10**dec)) * usd_per_unit * Decimal(100)
    return int(val.quantize(Decimal(1), rounding=ROUND_HALF_EVEN))


def allocate(total_cents: int, weights: list[tuple[str, int]]) -> dict[str, int]:
    """Split `total_cents` over (line_id, weight) pairs by largest remainder; the shares sum to `total_cents`."""
    if len(weights) == 1:
        return {weights[0][0]: total_cents}
    weight_sum = sum(w for _, w in weights)
    if weight_sum == 0:
        return {line_id: 0 for line_id, _ in weights}
    split = {line_id: divmod(total_cents * w, weight_sum) for line_id, w in weights}
    shares = {line_id: q for line_id, (q, _) in split.items()}
    leftover = total_cents - sum(shares.values())
    for line_id in sorted(split.keys(), key=lambda k: (-split[k][1], k))[:leftover]:
        shares[line_id] += 1
    return shares
