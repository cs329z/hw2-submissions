"""Daily FX rates and conversion to USD."""

import bisect
import csv
from datetime import date
from decimal import Decimal


def load_rates(path):
    """Return {currency: [(date, usd_per_unit), ...]} sorted by date, lowercase codes."""
    rates = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            day = date.fromisoformat(row["date"])
            rates.setdefault(row["currency"].lower(), []).append(
                (day, Decimal(row["usd_per_unit"]))
            )
    for series in rates.values():
        series.sort()
    return rates


class RateTable:
    def __init__(self, rates):
        self._dates = {c: [d for d, _ in series] for c, series in rates.items()}
        self._values = {c: [v for _, v in series] for c, series in rates.items()}

    def usd_per_unit(self, currency, on_date):
        """USD per major unit of `currency` on `on_date`."""
        if currency == "usd":
            return Decimal(1)
        dates = self._dates[currency]
        i = bisect.bisect_left(dates, on_date)
        if i == len(dates):
            i -= 1
        return self._values[currency][i]
