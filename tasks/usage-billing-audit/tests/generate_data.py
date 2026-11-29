"""Generate a billing dataset (events.csv, customers.json, pricing.json).

Development tool used to build the visible dataset in environment/app/data and
the hidden datasets in tests/data. Deterministic for a given seed:

    python generate_data.py --seed 329 --out ../environment/app/data
"""

from __future__ import annotations

import argparse
import csv
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

OFFSETS = ["-08:00", "-07:00", "-05:00", "+00:00", "Z", "+01:00", "+02:00", "+05:30", "+09:00"]
COUNTRIES = ["US", "DE", "GB", "FR", "CA"]
MONTHS = [(2026, 9), (2026, 10), (2026, 11)]


def fmt(dt_utc: datetime, offset: str) -> str:
    if offset == "Z":
        return dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    sign = 1 if offset[0] == "+" else -1
    hours, minutes = int(offset[1:3]), int(offset[4:6])
    tz = timezone(sign * timedelta(hours=hours, minutes=minutes))
    return dt_utc.astimezone(tz).isoformat()


def pricing_for(variant: int) -> dict:
    if variant == 0:
        return {
            "currency": "USD",
            "storage_cents_per_gb_hour": "1.25",
            "plans": {
                "free": {"minimum_cents": 0, "storage_discount_pct": 0, "api_calls_tiers": [
                    {"up_to": 10000, "cents_per_unit": "0"},
                    {"up_to": None, "cents_per_unit": "0.05"}]},
                "pro": {"minimum_cents": 5000, "storage_discount_pct": 0, "api_calls_tiers": [
                    {"up_to": 50000, "cents_per_unit": "0"},
                    {"up_to": 1000000, "cents_per_unit": "0.04"},
                    {"up_to": None, "cents_per_unit": "0.025"}]},
                "enterprise": {"minimum_cents": 50000, "storage_discount_pct": 20, "api_calls_tiers": [
                    {"up_to": 200000, "cents_per_unit": "0"},
                    {"up_to": 2000000, "cents_per_unit": "0.03"},
                    {"up_to": None, "cents_per_unit": "0.015"}]},
            },
            "tax_rates_pct": {"US": "0", "DE": "19", "GB": "20", "FR": "20", "CA": "5"},
        }
    return {
        "currency": "USD",
        "storage_cents_per_gb_hour": "1.15",
        "plans": {
            "free": {"minimum_cents": 0, "storage_discount_pct": 0, "api_calls_tiers": [
                {"up_to": 5000, "cents_per_unit": "0"},
                {"up_to": None, "cents_per_unit": "0.06"}]},
            "pro": {"minimum_cents": 4900, "storage_discount_pct": 10, "api_calls_tiers": [
                {"up_to": 25000, "cents_per_unit": "0"},
                {"up_to": 500000, "cents_per_unit": "0.045"},
                {"up_to": None, "cents_per_unit": "0.03"}]},
            "enterprise": {"minimum_cents": 75000, "storage_discount_pct": 25, "api_calls_tiers": [
                {"up_to": 100000, "cents_per_unit": "0"},
                {"up_to": 1500000, "cents_per_unit": "0.035"},
                {"up_to": None, "cents_per_unit": "0.0175"}]},
        },
        "tax_rates_pct": {"US": "0", "DE": "19", "GB": "20", "FR": "20", "CA": "5"},
    }


def utc(y, m, d, h=0, mi=0, s=0):
    return datetime(y, m, d, h, mi, s, tzinfo=timezone.utc)


def make_customers(rng: random.Random, prefix: str) -> list[dict]:
    customers = []
    # (plan history spec, scale) chosen so every rule matters for October.
    specs = [
        ("free", None, 1), ("free", None, 2), ("pro", None, 30), ("pro", None, 60),
        ("pro", None, 0),  # no usage at all: minimum only
        ("enterprise", None, 120), ("enterprise", None, 15),
        ("pro", ("enterprise", utc(2026, 11, 12, 16)), 70),      # upgraded after October
        ("free", ("pro", utc(2026, 10, 17, 9)), 25),             # upgraded during October
        ("pro", ("free", utc(2026, 11, 3, 2)), 3),               # downgraded after October
        ("pro", ("enterprise", utc(2026, 11, 1, 6, 30)), 90),    # local Oct 31 evening, UTC Nov 1
        ("enterprise", ("pro", utc(2026, 10, 31, 20)), 40),      # UTC Oct 31, local Nov 1 in +05:30
        ("free", None, 2),
        ("pro", None, 45),
    ]
    for i, (plan0, change, scale) in enumerate(specs):
        cid = f"{prefix}{i + 1:03d}"
        country = COUNTRIES[i % len(COUNTRIES)]
        created = utc(2026, rng.randint(1, 8), rng.randint(1, 28), rng.randint(0, 23))
        history = [{"plan": plan0, "effective": fmt(created, rng.choice(OFFSETS))}]
        if change:
            off = "-07:00" if change[1].day == 1 else ("+05:30" if change[1].hour >= 19 else rng.choice(OFFSETS))
            history.append({"plan": change[0], "effective": fmt(change[1], off)})
        if rng.random() < 0.3:
            rng.shuffle(history)
        customers.append({
            "id": cid,
            "name": f"Customer {cid}",
            "country": country,
            "tax_exempt": country in ("DE", "GB") and i % 3 == 0,
            "created_at": fmt(created, rng.choice(OFFSETS)),
            "plan_history": history,
            "_scale": scale,
        })
    # A customer that signs up on Nov 1 in UTC (Oct 31 local time).
    late = utc(2026, 11, 1, 3, 15)
    customers.append({
        "id": f"{prefix}{len(specs) + 1:03d}", "name": "Late signup", "country": "US",
        "tax_exempt": False, "created_at": fmt(late, "-07:00"),
        "plan_history": [{"plan": "pro", "effective": fmt(late, "-07:00")}], "_scale": 20,
    })
    for c in customers:
        c["parent_id"] = None
    # Child accounts, billed on their parent's invoice.
    for parent_index, country, plan, scale in [(6, "DE", "free", 50), (4, "US", "pro", 20), (3, "CA", "free", 10)]:
        parent = customers[parent_index - 1]
        created = utc(2026, rng.randint(2, 8), rng.randint(1, 28), rng.randint(0, 23))
        customers.append({
            "id": f"{prefix}{len(customers) + 1:03d}", "name": f"{parent['name']} (sub-account)",
            "country": country, "tax_exempt": False, "created_at": fmt(created, rng.choice(OFFSETS)),
            "plan_history": [{"plan": plan, "effective": fmt(created, rng.choice(OFFSETS))}],
            "parent_id": parent["id"], "_scale": scale,
        })
    return customers


def make_credits(rng: random.Random, customers: list[dict], prefix: str) -> list[dict]:
    by_index = {i + 1: c for i, c in enumerate(customers)}
    child_of_6 = next(c for c in customers if c["parent_id"] == by_index[6]["id"])
    specs = [
        # (customer, granted UTC, expires UTC, amount range, offset for expires)
        (by_index[3], utc(2026, 9, 10, 12), utc(2027, 3, 1), (6000, 12000), None),
        (by_index[6], utc(2026, 8, 20, 9), utc(2026, 12, 31), (60000, 90000), None),   # granted before the data starts
        (by_index[4], utc(2026, 9, 2, 15), utc(2026, 10, 15), (60000, 90000), None),   # expires mid October, leftover is lost
        (by_index[4], utc(2026, 8, 25, 8), utc(2027, 1, 31), (20000, 40000), None),   # granted earlier, expires later
        (by_index[14], utc(2026, 10, 5, 10), utc(2026, 11, 1, 3), (2000, 4000), "-07:00"),  # local Oct 31, UTC Nov 1
        (child_of_6, utc(2026, 10, 1, 18), utc(2027, 6, 30), (15000, 25000), None),    # child credit used by parent
        (by_index[9], utc(2026, 11, 5, 11), utc(2027, 2, 28), (3000, 6000), None),     # granted after October
        (by_index[7], utc(2026, 9, 25, 7), utc(2026, 11, 30), (80000, 120000), None),  # carries into October, expires before end of November
    ]
    order = list(range(len(specs)))
    rng.shuffle(order)
    credits = []
    for n, i in enumerate(order):
        cust, granted, expires, (lo, hi), exp_off = specs[i]
        credits.append({
            "credit_id": f"CR-{prefix}{n + 1:03d}",
            "customer_id": cust["id"],
            "amount_cents": rng.randint(lo // 100, hi // 100) * 100,
            "granted_at": fmt(granted, rng.choice(OFFSETS)),
            "expires_at": fmt(expires, exp_off or rng.choice(OFFSETS)),
            "reason": rng.choice(["promotion", "service credit", "migration incentive", "goodwill"]),
        })
    return credits


def make_events(rng: random.Random, customers: list[dict], prefix: str) -> list[dict]:
    rows = []
    counter = 0

    def new_id():
        nonlocal counter
        counter += 1
        return f"{prefix}evt_{counter:06d}"

    for c in customers:
        scale = c["_scale"]
        if scale == 0:
            continue
        created = datetime.fromisoformat(c["created_at"].replace("Z", "+00:00")).astimezone(timezone.utc)
        for (y, m) in MONTHS:
            start = utc(y, m, 1)
            end = utc(y + (m == 12), m % 12 + 1, 1)
            n = rng.randint(18, 30)
            for k in range(n):
                if k < 3:
                    # Cluster events within a few hours of the UTC month boundaries.
                    edge = start if k % 2 == 0 else end
                    ts = edge + timedelta(minutes=rng.randint(-600, 600))
                else:
                    ts = start + timedelta(seconds=rng.randint(0, int((end - start).total_seconds()) - 1))
                if ts < created:
                    continue
                if rng.random() < 0.6:
                    metric = "api_calls"
                    qty = str(rng.randint(200, 2200) * scale)
                else:
                    metric = "storage_gb_hours"
                    qty = f"{rng.randint(10, 900) * max(1, scale // 10) / 4:.2f}"
                rows.append({
                    "event_id": new_id(), "customer_id": c["id"],
                    "_utc": ts, "timestamp": fmt(ts, rng.choice(OFFSETS)),
                    "metric": metric, "quantity": qty, "corrects_event_id": "",
                })

    # Corrections: partial reversals posted 1-6 days later (often in the next month).
    originals = [r for r in rows]
    for r in rng.sample(originals, k=max(6, len(originals) // 25)):
        later = r["_utc"] + timedelta(days=rng.randint(1, 6), hours=rng.randint(0, 23))
        if r["metric"] == "api_calls":
            qty = "-" + str(int(r["quantity"]) // rng.choice([2, 4, 5]))
        else:
            qty = f"-{float(r['quantity']) / 2:.2f}"
        rows.append({
            "event_id": new_id(), "customer_id": r["customer_id"], "_utc": later,
            "timestamp": fmt(later, rng.choice(OFFSETS)), "metric": r["metric"],
            "quantity": qty, "corrects_event_id": r["event_id"],
        })
    # Orphan corrections that reference events not in this export.
    for c in rng.sample([c for c in customers if c["_scale"]], k=3):
        ts = utc(2026, 10, rng.randint(5, 25), rng.randint(0, 23))
        rows.append({
            "event_id": new_id(), "customer_id": c["id"], "_utc": ts,
            "timestamp": fmt(ts, rng.choice(OFFSETS)), "metric": "api_calls",
            "quantity": "-" + str(rng.randint(1000, 9000)),
            "corrects_event_id": f"{prefix}evt_9{rng.randint(10000, 99999)}",
        })

    rows.sort(key=lambda r: r["_utc"])
    # Duplicate deliveries from ingestion retries: identical rows appear again later.
    for r in rng.sample(rows, k=max(8, len(rows) // 20)):
        rows.insert(rng.randint(rows.index(r) + 1, len(rows)), dict(r))
    return rows


def add_edge_cases(rng, customers, events, credits, prefix) -> None:
    """Natural situations that do not occur in the visible dataset (hidden sets only)."""
    by_index = {i + 1: c for i, c in enumerate(customers)}
    # Plan changes effective exactly at the first instant of a month (UTC).
    by_index[3]["plan_history"].append({"plan": "enterprise", "effective": "2026-11-01T00:00:00Z"})
    by_index[14]["plan_history"].append({"plan": "free", "effective": "2026-10-01T00:00:00+00:00"})
    by_index[2]["plan_history"].append({"plan": "pro", "effective": "2026-12-01T01:00:00+01:00"})
    # Credits that expire exactly at the first instant of a month.
    credits.append({"credit_id": f"CR-{prefix}901", "customer_id": by_index[5]["id"], "amount_cents": 20000,
                    "granted_at": "2026-09-15T12:00:00Z", "expires_at": "2026-11-01T00:00:00Z", "reason": "promotion"})
    credits.append({"credit_id": f"CR-{prefix}902", "customer_id": by_index[10]["id"], "amount_cents": 50000,
                    "granted_at": "2026-08-20T12:00:00Z", "expires_at": "2026-10-01T02:00:00+02:00", "reason": "goodwill"})
    # Retried deliveries whose retry row carries a later, re-stamped timestamp
    # that falls in the next month. The first occurrence is the real event.
    usage = [r for r in events if not r["corrects_event_id"]]
    near_end = [r for r in usage if r["_utc"].day == 30 and r["_utc"].month == 9 or
                r["_utc"].day == 31 and r["_utc"].month == 10]
    near_end = [r for r in near_end if r["_utc"].hour >= 18]
    for r in rng.sample(near_end, k=min(6, len(near_end))):
        retry = dict(r)
        retry["_utc"] = r["_utc"] + timedelta(hours=8)
        retry["timestamp"] = fmt(retry["_utc"], rng.choice(OFFSETS))
        events.insert(events.index(r) + 1 + rng.randint(0, 20), retry)
    # A customer whose October storage usage is entirely reversed by corrections.
    cid = by_index[13]["id"]
    oct_storage = [r for r in usage if r["customer_id"] == cid and r["metric"] == "storage_gb_hours"
                   and r["_utc"].month == 10 and r["_utc"].year == 2026]
    for n, r in enumerate(oct_storage):
        later = r["_utc"] + timedelta(days=rng.randint(1, 9))
        events.append({"event_id": f"{prefix}evt_8{n:05d}", "customer_id": cid, "_utc": later,
                       "timestamp": fmt(later, rng.choice(OFFSETS)), "metric": "storage_gb_hours",
                       "quantity": "-" + r["quantity"], "corrects_event_id": r["event_id"]})


def generate(seed: int, out: Path, prefix: str, variant: int, edge: bool = False) -> None:
    rng = random.Random(seed)
    customers = make_customers(rng, prefix)
    events = make_events(rng, customers, prefix)
    credits = make_credits(rng, customers, prefix)
    if edge:
        add_edge_cases(rng, customers, events, credits, prefix)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "events.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["event_id", "customer_id", "timestamp", "metric", "quantity", "corrects_event_id"])
        w.writeheader()
        for r in events:
            w.writerow({k: v for k, v in r.items() if not k.startswith("_")})
    clean = [{k: v for k, v in c.items() if not k.startswith("_")} for c in customers]
    (out / "customers.json").write_text(json.dumps(clean, indent=2) + "\n")
    (out / "pricing.json").write_text(json.dumps(pricing_for(variant), indent=2) + "\n")
    (out / "credits.json").write_text(json.dumps(credits, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--prefix", default="C")
    p.add_argument("--variant", type=int, default=0)
    p.add_argument("--edge", action="store_true", help="add edge cases (hidden datasets)")
    a = p.parse_args()
    generate(a.seed, a.out, a.prefix, a.variant, a.edge)
