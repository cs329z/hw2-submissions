"""Payflow amounts and USD cents."""

from decimal import Decimal

CENT = Decimal("0.01")


def to_major_units(amount, currency):
    """Convert a Payflow amount (an integer in minor units) to major units."""
    if currency == "jpy":  # yen has no minor unit
        return Decimal(amount)
    return Decimal(amount) / 100


def to_cents(usd):
    """Round a USD amount to whole cents."""
    return usd.quantize(CENT)
