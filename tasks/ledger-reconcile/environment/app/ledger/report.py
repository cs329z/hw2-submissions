"""Aggregate revenue events into the monthly report."""

import json
from datetime import datetime, timezone

from .money import to_cents, to_major_units


def build_report(events, rate_table):
    """Return {"YYYY-MM": {...}} with USD totals for each reporting month."""
    months = {}
    for event in events:
        obj = event["data"]["object"]
        when = _utc(event["created"])
        totals = months.setdefault(when.strftime("%Y-%m"), _empty_totals())

        def usd(amount, on_date):
            major = to_major_units(amount, obj["currency"])
            return to_cents(major * rate_table.usd_per_unit(obj["currency"], on_date))

        kind = event["type"]
        if kind == "charge.succeeded":
            totals["gross"] += usd(obj["amount"], when.date())
            totals["charge_count"] += 1
        elif kind == "charge.refunded":
            refunded = obj["amount_refunded"]
            rate_date = when.date()  # the rate on the day the money moved
            totals["refunds"] += usd(refunded, rate_date)
            totals["refund_count"] += 1
        elif kind == "charge.dispute.funds_withdrawn":
            totals["disputes"] += usd(obj["amount"], when.date())

    return {
        month: {
            "gross_usd": _fmt(t["gross"]),
            "refunds_usd": _fmt(t["refunds"]),
            "disputes_usd": _fmt(t["disputes"]),
            "net_usd": _fmt(t["gross"] - t["refunds"] - t["disputes"]),
            "charge_count": t["charge_count"],
            "refund_count": t["refund_count"],
        }
        for month, t in sorted(months.items())
    }


def write_report(report, path):
    with open(path, "w") as f:
        json.dump(report, f, indent=2, sort_keys=True)
        f.write("\n")


def _utc(timestamp):
    return datetime.fromtimestamp(timestamp, tz=timezone.utc)


def _empty_totals():
    return {"gross": 0, "refunds": 0, "disputes": 0, "charge_count": 0, "refund_count": 0}


def _fmt(value):
    return f"{value:.2f}"
