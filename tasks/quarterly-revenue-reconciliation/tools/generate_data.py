#!/usr/bin/env python3
"""Generate the SYNTHETIC datasets for the quarterly-revenue-reconciliation task.

ALL DATA PRODUCED BY THIS SCRIPT IS FABRICATED. It is not derived from any real
company, customer, or financial record. Synthetic data is required here for two
reasons:

  1. The verifier needs an exact ground truth. Because every row is generated
     from known rules, the correct answer is computed by construction rather
     than estimated.
  2. It cannot have leaked into any model's pretraining corpus, so an attempt's
     outcome reflects reasoning rather than memorisation.

This script is deliberately NOT copied into the task image: the agent must
discover the data-quality problems by inspecting the data, not by reading the
generator.

The agent is graded on a reusable script, so FOUR datasets are generated:

  instance A  seed 329   2025Q3  <- also copied to the image as /app/data
  instance B  seed 977   2025Q3  held out; same shape, different numbers
  instance C  seed 541   2025Q4  held out; SPANS THE END OF DST ON 2025-11-02
  instance D  seed 1103  2025Q2  held out; a six-day gap in the published rates
  instance E  seed 2207  2026Q1  held out; SPANS THE START OF DST ON 2026-03-08

Planted defects (each stated in the policy, none hidden):
  A  superseded order rows        -- same order_id, older updated_at
  B  quarter-boundary orders      -- UTC and Pacific disagree about the quarter
  C  cross-quarter refunds        -- in both directions
  D  per-date FX                  -- rates move, and are published on business
                                     days only, so a direct date lookup misses
  E  superseded refund rows       -- same refund_id, older updated_at
  F  fully refunded orders        -- excluded from the count, still subtracted
  G  the same sale exported twice -- under TWO DIFFERENT order_ids, so the
                                     order_id supersession rule cannot see it.
                                     The policy states only the principle (one
                                     sale counts once); the signature that
                                     identifies a duplicate is left to be
                                     inferred from the data.

Run:  uv run --no-project python tools/generate_data.py
"""

from __future__ import annotations

import csv
import json
import random
import shutil
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

UTC = timezone.utc
HERE = Path(__file__).resolve().parent.parent
IMAGE_DATA = HERE / "environment" / "data"
INSTANCES = HERE / "tests" / "instances"

# ---------------------------------------------------------------------------
# Pacific time, written out explicitly.
#
# The oracle resolves America/Los_Angeles through zoneinfo. This generator
# instead encodes the US DST rule by hand, so that the two implementations do
# not share a timezone library. Agreement between them is then real evidence
# rather than the same call made twice.
#
# DST (UTC-7) ran 2025-03-09 10:00Z .. 2025-11-02 09:00Z, and resumes
# 2026-03-08 10:00Z. Outside those spans Pacific time is UTC-8.
# ---------------------------------------------------------------------------
DST_SPANS = [
    (datetime(2025, 3, 9, 10, tzinfo=UTC), datetime(2025, 11, 2, 9, tzinfo=UTC)),
    (datetime(2026, 3, 8, 10, tzinfo=UTC), datetime(2026, 11, 1, 9, tzinfo=UTC)),
]


def pacific_offset_hours(dt: datetime) -> int:
    return 7 if any(lo <= dt < hi for lo, hi in DST_SPANS) else 8


def pacific_date(dt: datetime) -> date:
    return (dt - timedelta(hours=pacific_offset_hours(dt))).date()


def local_midnight_utc(y: int, m: int, d: int) -> datetime:
    """The UTC instant at which Pacific local time is exactly y-m-d 00:00."""
    for off in (7, 8):
        cand = datetime(y, m, d, off, tzinfo=UTC)
        if pacific_offset_hours(cand) == off:
            return cand
    raise AssertionError("no consistent Pacific offset")


def quarter_bounds(quarter: str) -> tuple[datetime, datetime]:
    year, qn = int(quarter[:4]), int(quarter[-1])
    start_month = 3 * (qn - 1) + 1
    end_year, end_month = (year, start_month + 3) if qn < 4 else (year + 1, 1)
    return local_midnight_utc(year, start_month, 1), local_midnight_utc(end_year, end_month, 1)


def iso(dt: datetime) -> str:
    return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


CURRENCIES = ["USD"] * 80 + ["EUR"] * 13 + ["JPY"] * 7
STATUSES = ["completed"] * 85 + ["cancelled"] * 8 + ["pending"] * 7

HOLIDAYS = {
    date(2025, 1, 1), date(2025, 4, 18), date(2025, 5, 26), date(2025, 6, 19),
    date(2025, 7, 4), date(2025, 9, 1), date(2025, 11, 27), date(2025, 12, 25),
    date(2026, 1, 1), date(2026, 4, 3),
}


def build(
    *,
    seed: int,
    quarter: str,
    out_dir: Path,
    n_unique_orders: int = 2800,
    extra_rate_outage: tuple[date, int] | None = None,
) -> dict:
    """Write one instance's three CSVs and return its ground truth."""
    rng = random.Random(seed)

    q_start, q_end = quarter_bounds(quarter)
    order_lo = q_start - timedelta(days=92)
    order_hi = q_end + timedelta(days=31)
    fx_lo = order_lo.date() - timedelta(days=10)
    fx_hi = order_hi.date() + timedelta(days=60)

    # Dates with no published rate: weekends, market holidays, and for
    # instance D a multi-day outage at the bank.
    outage: set[date] = set()
    if extra_rate_outage is not None:
        first, days = extra_rate_outage
        outage = {first + timedelta(days=i) for i in range(days)}

    def published(d: date) -> bool:
        return d.weekday() < 5 and d not in HOLIDAYS and d not in outage

    # --- FX: random walk, published days only -----------------------------
    fx: dict[tuple[str, date], float] = {}
    level = {"EUR": 1.0800, "JPY": 0.006700}
    drift = {"EUR": 0.0, "JPY": 0.0}
    d = fx_lo
    while d <= fx_hi:
        if published(d):
            fx[("USD", d)] = 1.0
            for cur in ("EUR", "JPY"):
                drift[cur] = max(-0.05, min(0.05, drift[cur] + rng.gauss(0, 0.0055)))
                fx[(cur, d)] = round(level[cur] * (1 + drift[cur]), 6)
        d += timedelta(days=1)

    def rate(currency: str, on: date) -> float:
        probe = on
        for _ in range(30):
            if (currency, probe) in fx:
                return fx[(currency, probe)]
            probe -= timedelta(days=1)
        raise KeyError(f"no published rate at or before {on} for {currency}")

    def usd(amount: float, currency: str, on: date) -> float:
        return amount * rate(currency, on)

    def q(amount: float, currency: str) -> float:
        return float(round(amount)) if currency == "JPY" else round(amount, 2)

    def amount_for(currency: str) -> float:
        base = min(round(rng.lognormvariate(5.0, 0.75), 2), 6000.0)
        return float(round(base * 150)) if currency == "JPY" else round(base, 2)

    def rand_dt(lo: datetime, hi: datetime) -> datetime:
        return lo + timedelta(seconds=rng.randint(0, int((hi - lo).total_seconds())))

    # --- Orders ------------------------------------------------------------
    orders: list[dict] = []
    for i in range(n_unique_orders):
        created = rand_dt(order_lo, order_hi)
        cur = rng.choice(CURRENCIES)
        orders.append(
            {
                "order_id": f"ORD-{100000 + i}",
                "customer_id": f"CUS-{rng.randint(1000, 1899)}",
                "created_at": created,
                "updated_at": created + timedelta(minutes=rng.randint(0, 240)),
                "currency": cur,
                "amount": amount_for(cur),
                "status": rng.choice(STATUSES),
            }
        )

    next_id = [n_unique_orders]

    def add_order(created: datetime, status: str) -> dict:
        cur = rng.choice(CURRENCIES)
        o = {
            "order_id": f"ORD-{100000 + next_id[0]}",
            "customer_id": f"CUS-{rng.randint(1000, 1899)}",
            "created_at": created,
            "updated_at": created + timedelta(minutes=rng.randint(0, 240)),
            "currency": cur,
            "amount": amount_for(cur),
            "status": status,
        }
        next_id[0] += 1
        orders.append(o)
        return o

    # Defect B: the window where UTC and Pacific disagree about the quarter.
    # Placed at both ends so the two errors cannot cancel out. The window is
    # 7 or 8 hours wide depending on whether DST is in effect at that end.
    for boundary in (q_start, q_end):
        width = pacific_offset_hours(boundary) * 3600
        utc_midnight = boundary - timedelta(seconds=width)
        for _ in range(13 if boundary is q_start else 12):
            add_order(utc_midnight + timedelta(seconds=rng.randint(0, width - 1)), "completed")

    # Defect A: superseded order rows.
    stale_orders: list[dict] = []

    def stale_order(o: dict, *, amount=None, status=None) -> None:
        row = dict(o)
        row["updated_at"] = o["created_at"] - timedelta(minutes=rng.randint(1, 30))
        if amount is not None:
            row["amount"] = amount
        if status is not None:
            row["status"] = status
        stale_orders.append(row)

    pool = [
        o for o in orders
        if o["status"] == "completed" and q_start <= o["created_at"] < q_end
    ]
    rng.shuffle(pool)
    for o in pool[:25]:
        stale_order(o, amount=q(o["amount"] * rng.choice([0.55, 0.7, 1.4, 1.8, 2.2]), o["currency"]))
    for o in pool[25:35]:
        stale_order(o, status="pending")
    for o in pool[35:40]:
        stale_order(o)              # stale row still says completed
        o["status"] = "cancelled"   # authoritative row says cancelled

    # --- Refunds -----------------------------------------------------------
    by_id = {o["order_id"]: o for o in orders}
    refunds: list[dict] = []
    stale_refunds: list[dict] = []

    candidates = [
        o["order_id"] for o in orders
        if o["status"] == "completed" and q_start <= o["created_at"] < q_end
    ]
    older = [
        o["order_id"] for o in orders
        if o["status"] == "completed" and o["created_at"] < q_start
    ]
    rng.shuffle(candidates)
    rng.shuffle(older)

    def add_refund(order_id: str, refunded_at: datetime, frac: float) -> dict:
        o = by_id[order_id]
        r = {
            "refund_id": f"REF-{90000 + len(refunds)}",
            "order_id": order_id,
            "refunded_at": refunded_at,
            "updated_at": refunded_at + timedelta(minutes=rng.randint(5, 600)),
            "currency": o["currency"],
            "amount": q(o["amount"] * frac, o["currency"]),
        }
        refunds.append(r)
        return r

    def inside(order_id: str, lo: int, hi: int) -> datetime:
        created = by_id[order_id]["created_at"]
        return min(created + timedelta(days=rng.randint(lo, hi)), q_end - timedelta(hours=1))

    cursor = [0]

    def take(n: int) -> list[str]:
        picked = candidates[cursor[0]:cursor[0] + n]
        cursor[0] += n
        return picked

    # Defect F: a single refund covering the whole order.
    for oid in take(12):
        add_refund(oid, inside(oid, 1, 60), 1.0)

    # Defect F: two refunds that together cover the order.
    for oid in take(6):
        add_refund(oid, inside(oid, 1, 25), 0.6)
        add_refund(oid, inside(oid, 26, 55), 0.45)

    # Defect E + F: the stale row claims a full refund, the authoritative row
    # a partial one. Skipping refund supersession both overstates refunds and
    # understates the order count.
    for oid in take(8):
        r = add_refund(oid, inside(oid, 1, 60), 0.3)
        stale = dict(r)
        stale["amount"] = q(by_id[oid]["amount"], by_id[oid]["currency"])
        stale["updated_at"] = r["updated_at"] - timedelta(hours=rng.randint(1, 20))
        stale_refunds.append(stale)

    normal = take(170)
    for oid in normal:
        add_refund(oid, inside(oid, 1, 60), rng.choice([0.25, 0.4, 0.6]))

    # Defect E: stale rows carrying a different amount.
    normal_set = set(normal)
    for r in rng.sample([r for r in refunds if r["order_id"] in normal_set], 7):
        stale = dict(r)
        stale["amount"] = q(r["amount"] * rng.choice([0.4, 0.5, 1.6]), r["currency"])
        stale["updated_at"] = r["updated_at"] - timedelta(hours=rng.randint(1, 20))
        stale_refunds.append(stale)

    # Defect C, direction 1: quarter order refunded after the quarter closed.
    for oid in take(10):
        add_refund(oid, q_end + timedelta(days=rng.randint(2, 50)), rng.choice([0.3, 0.5]))

    # Defect C, direction 2: older order refunded during the quarter.
    for oid in older[:10]:
        add_refund(oid, q_start + timedelta(days=rng.randint(2, 80)), rng.choice([0.3, 0.5, 1.0]))

    # --- Defect G: the same sale exported twice under two different order_ids.
    # Only orders with no refunds are twinned, so refund attribution never
    # depends on which of the two ids is kept.
    refunded_ids = {r["order_id"] for r in refunds} | {r["order_id"] for r in stale_refunds}
    stale_ids = {o["order_id"] for o in stale_orders}
    twinnable = [
        o for o in orders
        if o["status"] == "completed"
        and q_start <= o["created_at"] < q_end
        and o["order_id"] not in refunded_ids
        and o["order_id"] not in stale_ids
    ]
    rng.shuffle(twinnable)
    twins = []
    for o in twinnable[:45]:
        twin = dict(o)
        twin["order_id"] = f"ORD-{100000 + next_id[0]}"
        next_id[0] += 1
        twin["updated_at"] = o["created_at"] + timedelta(minutes=rng.randint(0, 240))
        twins.append(twin)
    orders.extend(twins)

    # A genuine pair of distinct sales must never collide on the signature, so
    # that any reasonable choice of signature gives the same answer.
    def sale_sig(o):
        return (o["customer_id"], o["created_at"], o["currency"], o["amount"])

    planted = {sale_sig(t) for t in twins}
    seen = {}
    for o in orders:
        sig = sale_sig(o)
        if sig in planted:
            continue
        assert sig not in seen, f"accidental signature collision: {sig}"
        seen[sig] = o["order_id"]

    # --- Ground truth ------------------------------------------------------
    order_rows = orders + stale_orders
    refund_rows = refunds + stale_refunds
    rng.shuffle(order_rows)
    rng.shuffle(refund_rows)

    def latest(rows: list[dict], key: str) -> list[dict]:
        out: dict[str, dict] = {}
        for r in rows:
            seen = out.get(r[key])
            if seen is None or r["updated_at"] >= seen["updated_at"]:
                out[r[key]] = r
        return list(out.values())

    recognised = {
        o["order_id"]: o
        for o in latest(order_rows, "order_id")
        if o["status"] == "completed" and q_start <= o["created_at"] < q_end
    }
    # One sale counts once, however many order_ids it was exported under.
    kept: dict[tuple, str] = {}
    for order_id in sorted(recognised):
        kept.setdefault(sale_sig(recognised[order_id]), order_id)
    counting = {order_id: recognised[order_id] for order_id in kept.values()}
    for o in counting.values():
        o["_fx_date"] = pacific_date(o["created_at"])

    gross = sum(usd(o["amount"], o["currency"], o["_fx_date"]) for o in counting.values())

    refunds_usd = 0.0
    per_order: dict[str, float] = {}
    for r in latest(refund_rows, "refund_id"):
        o = counting.get(r["order_id"])
        if o is None:
            continue
        refunds_usd += usd(r["amount"], r["currency"], o["_fx_date"])
        per_order[r["order_id"]] = per_order.get(r["order_id"], 0.0) + r["amount"]

    fully = {
        oid for oid, total in per_order.items()
        if total >= counting[oid]["amount"] - 1e-9
    }

    truth = {
        "net_revenue_usd": round(gross - refunds_usd, 2),
        "gross_revenue_usd": round(gross, 2),
        "refunds_usd": round(refunds_usd, 2),
        "orders_counted": len(counting) - len(fully),
    }

    # --- Write -------------------------------------------------------------
    out_dir.mkdir(parents=True, exist_ok=True)

    def money(v: float, cur: str) -> str:
        return f"{v:.0f}" if cur == "JPY" else f"{v:.2f}"

    with (out_dir / "orders.csv").open("w", newline="") as fh:
        w = csv.DictWriter(
            fh,
            fieldnames=[
                "order_id", "customer_id", "created_at", "updated_at",
                "currency", "amount", "status",
            ],
        )
        w.writeheader()
        for o in order_rows:
            w.writerow(
                {
                    "order_id": o["order_id"],
                    "customer_id": o["customer_id"],
                    "created_at": iso(o["created_at"]),
                    "updated_at": iso(o["updated_at"]),
                    "currency": o["currency"],
                    "amount": money(o["amount"], o["currency"]),
                    "status": o["status"],
                }
            )

    with (out_dir / "refunds.csv").open("w", newline="") as fh:
        w = csv.DictWriter(
            fh,
            fieldnames=["refund_id", "order_id", "refunded_at", "updated_at", "currency", "amount"],
        )
        w.writeheader()
        for r in refund_rows:
            w.writerow(
                {
                    "refund_id": r["refund_id"],
                    "order_id": r["order_id"],
                    "refunded_at": iso(r["refunded_at"]),
                    "updated_at": iso(r["updated_at"]),
                    "currency": r["currency"],
                    "amount": money(r["amount"], r["currency"]),
                }
            )

    with (out_dir / "fx_rates.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "currency", "usd_per_unit"])
        d = fx_lo
        while d <= fx_hi:
            if published(d):
                for cur in ("USD", "EUR", "JPY"):
                    w.writerow([d.isoformat(), cur, f"{fx[(cur, d)]:.6f}"])
            d += timedelta(days=1)

    longest_gap = 0
    d = fx_lo
    run = 0
    while d <= fx_hi:
        run = 0 if published(d) else run + 1
        longest_gap = max(longest_gap, run)
        d += timedelta(days=1)

    return {
        "quarter": quarter,
        "expected": truth,
        "_order_rows": len(order_rows),
        "_refund_rows": len(refund_rows),
        "_candidates": len(counting),
        "_recognised_before_collapse": len(recognised),
        "_twins": len(twins),
        "_fully_refunded": len(fully),
        "_longest_rate_gap_days": longest_gap,
        "_q_start_utc": iso(q_start),
        "_q_end_utc": iso(q_end),
    }


# ---------------------------------------------------------------------------
INSTANCE_SPECS = [
    ("A", dict(seed=329, quarter="2025Q3")),
    ("B", dict(seed=977, quarter="2025Q3")),
    ("C", dict(seed=541, quarter="2025Q4")),
    ("D", dict(seed=1103, quarter="2025Q2", extra_rate_outage=(date(2025, 5, 12), 6))),
    ("E", dict(seed=2207, quarter="2026Q1")),
]

if __name__ == "__main__":
    if INSTANCES.exists():
        shutil.rmtree(INSTANCES)

    manifest = {}
    for name, kwargs in INSTANCE_SPECS:
        info = build(out_dir=INSTANCES / name, **kwargs)
        manifest[name] = {"quarter": info["quarter"], "expected": info["expected"]}
        print(
            f"instance {name}  {info['quarter']}  "
            f"orders={info['_order_rows']}  refunds={info['_refund_rows']}  "
            f"recognised={info['_recognised_before_collapse']}->{info['_candidates']} "
            f"(twins={info['_twins']})  full={info['_fully_refunded']}  "
            f"max_rate_gap={info['_longest_rate_gap_days']}d"
        )
        print(f"             window {info['_q_start_utc']} .. {info['_q_end_utc']}")
        for k, v in info["expected"].items():
            print(f"             {k:20s} {v}")

    (INSTANCES.parent / "instances.json").write_text(json.dumps(manifest, indent=2) + "\n")

    # Instance A is the copy the agent develops against.
    if IMAGE_DATA.exists():
        shutil.rmtree(IMAGE_DATA)
    shutil.copytree(INSTANCES / "A", IMAGE_DATA)
    print(f"\n/app/data <- instance A")
