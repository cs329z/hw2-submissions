"""Seeded generator for meterbill datasets (customers, plans, events).

Events cluster around local month boundaries and DST transitions, and include
retried deliveries (same event_id, sometimes re-stamped), distinct events with
identical payloads, late arrivals and backfills. Events are written in the
order they were received.
"""

from __future__ import annotations

import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

PLANS = [
    {
        "name": "starter",
        "base_fee": "19.00",
        "meters": {
            "api_calls": [
                {"up_to": 1000, "unit_price": "0.0100"},
                {"up_to": 10000, "unit_price": "0.0085"},
                {"up_to": None, "unit_price": "0.0060"},
            ],
            "storage_gb": [{"up_to": None, "unit_price": "0.0250"}],
        },
    },
    {
        "name": "growth",
        "base_fee": "49.00",
        "meters": {
            "api_calls": [
                {"up_to": 5000, "unit_price": "0.0090"},
                {"up_to": 20000, "unit_price": "0.0075"},
                {"up_to": 60000, "unit_price": "0.0055"},
                {"up_to": None, "unit_price": "0.0040"},
            ],
            "egress_gb": [
                {"up_to": 100, "unit_price": "0.0000"},
                {"up_to": None, "unit_price": "0.0125"},
            ],
            "storage_gb": [{"up_to": None, "unit_price": "0.0230"}],
        },
    },
    {
        "name": "enterprise",
        "base_fee": "499.99",
        "meters": {
            "api_calls": [
                {"up_to": 50000, "unit_price": "0.0045"},
                {"up_to": 250000, "unit_price": "0.0035"},
                {"up_to": None, "unit_price": "0.0025"},
            ],
            "egress_gb": [{"up_to": None, "unit_price": "0.0105"}],
            "seats": [
                {"up_to": 10, "unit_price": "0.00"},
                {"up_to": None, "unit_price": "12.50"},
            ],
        },
    },
]

TIMEZONES = [
    "UTC",
    "America/Los_Angeles",
    "America/New_York",
    "America/St_Johns",
    "Europe/Berlin",
    "Asia/Kolkata",
    "Australia/Sydney",
    "Pacific/Auckland",
]

TAX_RATES = ["0", "0.0725", "0.0875", "0.19", "0.0625", "0.1"]
END_DATES = [None, None, None, "2026-12-15", "2027-01-31", "2026-11-01", "2027-02-27"]

START_DATES = ["2025-06-01", "2026-03-14", "2026-10-01", "2026-10-17", "2026-11-09",
               "2026-11-30", "2026-12-31", "2027-02-11", "2027-02-01", "2027-03-02"]

# Local wall-clock instants worth clustering events around.
HOTSPOTS = [
    "2026-10-01T00:00", "2026-11-01T00:00", "2026-12-01T00:00", "2027-01-01T00:00",
    "2027-02-01T00:00", "2027-03-01T00:00",
    "2026-11-01T01:30", "2026-10-25T02:30", "2026-10-04T02:30", "2026-09-27T02:30",
]

RANGE_START = datetime(2026, 9, 20, tzinfo=timezone.utc)
RANGE_END = datetime(2027, 3, 8, tzinfo=timezone.utc)


def _stamp(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _units(rng: random.Random, meter: str) -> int:
    if meter in ("api_calls", "jobs"):
        return rng.choice([1, 3, 7, 25, 99, 250, 1001, 2500, 4999])
    if meter == "seats":
        return rng.choice([0, 1, 2, 5])
    return rng.randint(0, 40)


UNUSUAL_TIMEZONES = [
    "Asia/Kathmandu",
    "Pacific/Chatham",
    "Australia/Lord_Howe",
    "Europe/Dublin",
    "Asia/Tehran",
    "America/Sao_Paulo",
]


def _price(rng: random.Random, places: int) -> str:
    return f"{rng.randint(0, 10 ** (places + 1)) / 10 ** places:.{places}f}"


def random_plans(rng: random.Random, n: int = 3) -> list[dict]:
    """Plans with random graduated tiers, prices and fees (up to 6 decimals)."""
    plans = []
    for i in range(n):
        meters = {}
        for meter in rng.sample(["api_calls", "storage_gb", "egress_gb", "seats", "jobs"], rng.randint(1, 4)):
            bounds = sorted(rng.sample(range(1, 3000), rng.randint(0, 3)))
            meters[meter] = [{"up_to": b, "unit_price": _price(rng, rng.randint(2, 6))} for b in bounds]
            meters[meter].append({"up_to": None, "unit_price": _price(rng, rng.randint(2, 6))})
        plans.append({"name": f"plan-{i}", "base_fee": _price(rng, rng.choice([2, 2, 4, 6])) , "meters": meters})
    return plans


def generate(out_dir: Path, seed: int, n_customers: int = 10, n_events: int = 2500,
             plans: list[dict] | None = None, timezones: list[str] | None = None) -> None:
    rng = random.Random(seed)
    plans = PLANS if plans is None else plans
    timezones = TIMEZONES if timezones is None else timezones
    out_dir.mkdir(parents=True, exist_ok=True)
    customers = []
    for i in range(n_customers):
        customers.append({
            "id": f"cust-{seed}-{i:02d}",
            "timezone": timezones[i % len(timezones)] if i < len(timezones) else rng.choice(timezones),
            "plan": plans[i % len(plans)]["name"],
            "start_date": START_DATES[(i + seed) % len(START_DATES)],
            "end_date": END_DATES[(i * 3 + seed) % len(END_DATES)],
            "tax_rate": TAX_RATES[(i + 2 * seed) % len(TAX_RATES)],
        })
    for cust in customers:
        if cust["end_date"] is not None and cust["end_date"] < cust["start_date"]:
            cust["end_date"] = None
    plan_by_name = {p["name"]: p for p in plans}

    events = []
    counter = 0
    span = (RANGE_END - RANGE_START).total_seconds()
    for _ in range(n_events):
        cust = rng.choice(customers)
        meter = rng.choice(sorted(plan_by_name[cust["plan"]]["meters"]))
        if rng.random() < 0.45:
            spot = datetime.fromisoformat(rng.choice(HOTSPOTS)).replace(tzinfo=ZoneInfo(cust["timezone"]))
            when = spot + timedelta(minutes=rng.randint(-14 * 60, 14 * 60))
        else:
            when = RANGE_START + timedelta(seconds=rng.randint(0, int(span)))
        delay = rng.random()
        if delay < 0.10:
            received = when + timedelta(hours=rng.randint(30, 9 * 24))   # late
        elif delay < 0.13:
            received = when + timedelta(days=rng.randint(25, 95))       # backfill
        else:
            received = when + timedelta(seconds=rng.randint(0, 3 * 3600))
        counter += 1
        event = {"event_id": f"evt-{seed}-{counter:06d}", "customer_id": cust["id"],
                 "meter": meter, "units": _units(rng, meter), "ts": _stamp(when),
                 "received_at": _stamp(received)}
        events.append(event)
        roll = rng.random()
        if roll < 0.06:
            # Retried delivery: same event_id, received later, sometimes re-stamped.
            retry = dict(event)
            retry["received_at"] = _stamp(received + timedelta(seconds=rng.randint(1, 3 * 86400)))
            if rng.random() < 0.6:
                retry["ts"] = _stamp(when + timedelta(seconds=rng.randint(1, 7200)))
            events.append(retry)
        elif roll < 0.10:
            # A distinct event that happens to share every other field.
            counter += 1
            events.append({**event, "event_id": f"evt-{seed}-{counter:06d}"})

    # An event for a meter outside the plan, which must be ignored.
    counter += 1
    events.append({"event_id": f"evt-{seed}-{counter:06d}", "customer_id": customers[0]["id"],
                   "meter": "gpu_hours", "units": 5, "ts": "2026-11-15T12:00:00Z",
                   "received_at": "2026-11-15T12:00:05Z"})
    events.sort(key=lambda e: e["received_at"])

    (out_dir / "customers.json").write_text(json.dumps(customers, indent=2) + "\n")
    (out_dir / "plans.json").write_text(json.dumps(plans, indent=2) + "\n")
    with open(out_dir / "events.jsonl", "w") as f:
        for event in events:
            f.write(json.dumps(event) + "\n")


if __name__ == "__main__":
    import sys

    generate(Path(sys.argv[1]), int(sys.argv[2]))
