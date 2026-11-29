"""Reference implementation of /app/SPEC.md, used to produce the expected reports.

It is written separately from the oracle patch (solution/fixes.py) and is
structured differently: a single pass over the export with an exponent table,
rates kept in a per-day dict and looked up by walking back one day at a time,
and integer minor units scaled with Decimal.scaleb. The two implementations
must agree on every held-out export (dev/check_variants.py checks this).
"""

import csv
import json
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")
EXPONENT = {"usd": 2, "eur": 2, "gbp": 2, "cad": 2, "jpy": 0, "kwd": 3}
MAX_LOOKBACK_DAYS = 31


def load_rates(path):
    table = defaultdict(dict)
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            table[row["currency"].lower()][date.fromisoformat(row["date"])] = Decimal(
                row["usd_per_unit"]
            )
    return table


def rate_for(table, currency, day):
    if currency == "usd":
        return Decimal(1)
    series = table[currency]
    for back in range(MAX_LOOKBACK_DAYS + 1):
        rate = series.get(day - timedelta(days=back))
        if rate is not None:
            return rate
    raise ValueError(f"no {currency} rate on or before {day}")


def utc(timestamp):
    return datetime.fromtimestamp(timestamp, tz=timezone.utc)


def compute_report(events_path, rates_path):
    table = load_rates(rates_path)
    seen = set()
    months = defaultdict(lambda: {"gross": Decimal(0), "refunds": Decimal(0),
                                  "disputes": Decimal(0), "charges": 0, "refund_n": 0})
    with open(events_path) as f:
        for line in f:
            if not line.strip():
                continue
            event = json.loads(line)
            if event["id"] in seen:
                continue
            seen.add(event["id"])
            if not event["livemode"]:
                continue
            obj = event["data"]["object"]
            when = utc(event["created"])
            kind = event["type"]
            if kind == "charge.succeeded":
                minor, rate_day, field, sign = obj["amount"], when.date(), "gross", 1
            elif kind == "charge.refunded":
                before = event["data"]["previous_attributes"]["amount_refunded"]
                minor = obj["amount_refunded"] - before
                rate_day, field, sign = utc(obj["created"]).date(), "refunds", 1
            elif kind == "charge.dispute.funds_withdrawn":
                minor, rate_day, field, sign = obj["amount"], when.date(), "disputes", 1
            elif kind == "charge.dispute.funds_reinstated":
                minor, rate_day, field, sign = obj["amount"], when.date(), "disputes", -1
            else:
                continue
            currency = obj["currency"]
            major = Decimal(minor).scaleb(-EXPONENT[currency])
            usd = (major * rate_for(table, currency, rate_day)).quantize(CENT, rounding=ROUND_HALF_UP)
            bucket = months[f"{when.year:04d}-{when.month:02d}"]
            bucket[field] += sign * usd
            if kind == "charge.succeeded":
                bucket["charges"] += 1
            elif kind == "charge.refunded":
                bucket["refund_n"] += 1
    return {
        month: {
            "gross_usd": f"{b['gross']:.2f}",
            "refunds_usd": f"{b['refunds']:.2f}",
            "disputes_usd": f"{b['disputes']:.2f}",
            "net_usd": f"{b['gross'] - b['refunds'] - b['disputes']:.2f}",
            "charge_count": b["charges"],
            "refund_count": b["refund_n"],
        }
        for month, b in sorted(months.items())
    }
