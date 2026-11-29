#!/bin/bash
# Reference solution. The oracle agent runs this script; the model attempts
# never see it.
#
# It writes the same deliverable the task asks for -- a general
# /app/reconcile.py -- rather than printing stored constants, so running the
# oracle exercises the whole task end to end on every graded instance.
#
# This is also an independent implementation of the Pacific calendar: the data
# generator encodes the US DST rule by hand, this resolves
# America/Los_Angeles through zoneinfo. The two agreeing to the cent on all
# four instances is what rules out a single shared mistake.
set -euo pipefail

cat <<'PY' > /app/reconcile.py
#!/usr/bin/env python3
"""Quarterly revenue close, per the controller's policy."""

import argparse
import csv
import json
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

PACIFIC = ZoneInfo("America/Los_Angeles")


def quarter_bounds(quarter):
    """[start, end) of a YYYYQn quarter, at midnight Pacific."""
    year, qn = int(quarter[:4]), int(quarter[-1])
    start_month = 3 * (qn - 1) + 1
    end_year, end_month = (year, start_month + 3) if qn < 4 else (year + 1, 1)
    return (
        datetime(year, start_month, 1, tzinfo=PACIFIC),
        datetime(end_year, end_month, 1, tzinfo=PACIFIC),
    )


def parse_utc(stamp):
    return datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def read_rows(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def latest_by(rows, key):
    """Collapse an append-only export to its authoritative row per key."""
    out = {}
    for r in rows:
        r["_updated"] = parse_utc(r["updated_at"])
        seen = out.get(r[key])
        if seen is None or r["_updated"] >= seen["_updated"]:
            out[r[key]] = r
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--quarter", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    q_start, q_end = quarter_bounds(args.quarter)

    # Published rates only; the bank skips weekends, holidays and outages.
    fx = {
        (r["currency"], r["date"]): float(r["usd_per_unit"])
        for r in read_rows(f"{args.data}/fx_rates.csv")
    }

    def rate(currency, on):
        """Rate published on `on`, else the most recent published rate before it."""
        probe = on
        for _ in range(400):
            key = (currency, probe.isoformat())
            if key in fx:
                return fx[key]
            probe -= timedelta(days=1)
        raise KeyError(f"no published rate at or before {on} for {currency}")

    orders = latest_by(read_rows(f"{args.data}/orders.csv"), "order_id")
    refunds = latest_by(read_rows(f"{args.data}/refunds.csv"), "refund_id")

    # Recognised orders: authoritative status completed, placed in the quarter
    # as the Pacific calendar sees it.
    recognised = {}
    for order_id, o in orders.items():
        placed = parse_utc(o["created_at"]).astimezone(PACIFIC)
        if o["status"] == "completed" and q_start <= placed < q_end:
            o["_fx_date"] = placed.date()
            o["_amount"] = float(o["amount"])
            recognised[order_id] = o

    # A replayed sale appears under two order_ids. The same customer, instant,
    # currency and amount is one sale, so keep a single record of it.
    kept = {}
    for order_id in sorted(recognised):
        o = recognised[order_id]
        kept.setdefault(
            (o["customer_id"], o["created_at"], o["currency"], o["amount"]), order_id
        )
    counting = {order_id: recognised[order_id] for order_id in kept.values()}

    gross = sum(o["_amount"] * rate(o["currency"], o["_fx_date"]) for o in counting.values())

    # Refunds follow the order they reverse, at that order's rate.
    refunds_usd = 0.0
    refunded = {}
    for r in refunds.values():
        o = counting.get(r["order_id"])
        if o is None:
            continue
        amount = float(r["amount"])
        refunds_usd += amount * rate(r["currency"], o["_fx_date"])
        refunded[r["order_id"]] = refunded.get(r["order_id"], 0.0) + amount

    # Orders refunded in full are not sales we kept: excluded from the count only.
    fully = {
        order_id
        for order_id, total in refunded.items()
        if total >= counting[order_id]["_amount"] - 1e-9
    }

    answer = {
        "net_revenue_usd": round(gross - refunds_usd, 2),
        "gross_revenue_usd": round(gross, 2),
        "refunds_usd": round(refunds_usd, 2),
        "orders_counted": len(counting) - len(fully),
    }

    with open(args.out, "w") as fh:
        json.dump(answer, fh, indent=2)
        fh.write("\n")

    print(json.dumps(answer, indent=2))


if __name__ == "__main__":
    main()
PY

chmod +x /app/reconcile.py

# Smoke-test the deliverable on the example export before handing it over.
python3 /app/reconcile.py --data /app/data --quarter 2025Q3 --out /app/answer.json
