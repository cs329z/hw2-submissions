"""Benchmark workload: an order-ingestion schema and a synthetic record generator."""

from __future__ import annotations

import random
from enum import Enum, IntEnum

from recordkit import Bool, Choice, Date, Float, Int, ListOf, Nested, Schema, Str


class Status(str, Enum):
    PENDING = "pending"
    PAID = "paid"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"
    CANCELED = "cancelled"  # alias (US spelling)


class Priority(IntEnum):
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4


class Region(Enum):
    NA = "na"
    EU = "eu"
    APAC = "apac"
    LATAM = "latam"
    MEA = "mea"


class Tag(Enum):
    GIFT = "gift"
    FRAGILE = "fragile"
    EXPRESS = "express"
    BULK = "bulk"
    RETURN = "return"
    VIP = "vip"
    PROMO = "promo"
    INTL = "intl"


Address = Schema(
    "Address",
    {
        "line1": Str(min_len=1, max_len=120),
        "city": Str(min_len=1, max_len=60),
        "postcode": Str(max_len=12),
        "region": Choice(Region, case_insensitive=True),
    },
)

LineItem = Schema(
    "LineItem",
    {
        "sku": Str(min_len=3, max_len=32),
        "qty": Int(min=1, max=1000),
        "unit_price": Float(min=0),
        "category": Choice(Tag, by_name=True),
    },
)

Order = Schema(
    "Order",
    {
        "order_id": Int(min=1),
        "customer": Str(min_len=1, max_len=80),
        "status": Choice(Status, by_name=True, case_insensitive=True),
        "priority": Choice(Priority),
        "placed_on": Date(),
        "express": Bool(),
        "total": Float(min=0),
        "ship_to": Nested(Address),
        "items": ListOf(Nested(LineItem), min_items=1, max_items=50),
        "tags": ListOf(Choice(Tag), max_items=8),
        "note": Str(max_len=500, required=False, nullable=True),
    },
)


def _status(rng: random.Random):
    r = rng.random()
    if r < 0.70:
        return rng.choice(["pending", "paid", "shipped", "delivered", "cancelled", "refunded"])
    if r < 0.80:
        return rng.choice(list(Status))
    if r < 0.90:
        return rng.choice(["PAID", "Shipped", "Delivered", "PENDING"])
    return rng.choice(["CANCELED", "REFUNDED", "canceled"])


def _priority(rng: random.Random):
    r = rng.random()
    if r < 0.75:
        return rng.randint(1, 4)
    if r < 0.90:
        return rng.choice(list(Priority))
    return str(rng.randint(1, 4))


def make_record(rng: random.Random, invalid_rate: float = 0.03) -> dict:
    n_items = rng.randint(1, 6)
    rec = {
        "order_id": rng.randint(1, 10**9),
        "customer": rng.choice(["Ada", "Grace", "Linus", "Barbara", "Ken", "Margaret"]) + f" #{rng.randint(1, 9999)}",
        "status": _status(rng),
        "priority": _priority(rng),
        "placed_on": f"2026-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}",
        "express": rng.random() < 0.2,
        "total": round(rng.uniform(1, 5000), 2),
        "ship_to": {
            "line1": f"{rng.randint(1, 999)} Main St",
            "city": rng.choice(["Paris", "Lagos", "Lima", "Osaka", "Austin"]),
            "postcode": f"{rng.randint(10000, 99999)}",
            "region": rng.choice(["na", "eu", "apac", "latam", "mea", "EU", "Apac"]),
        },
        "items": [
            {
                "sku": f"SKU-{rng.randint(1000, 99999)}",
                "qty": rng.randint(1, 20),
                "unit_price": round(rng.uniform(0.5, 400), 2),
                "category": rng.choice(["gift", "fragile", "bulk", "promo", "GIFT", "BULK", "VIP"]),
            }
            for _ in range(n_items)
        ],
        "tags": [rng.choice(list(Tag)).value for _ in range(rng.randint(0, 4))],
    }
    if rng.random() < 0.3:
        rec["note"] = rng.choice([None, "leave at door", "call first"])
    if rng.random() < invalid_rate:
        bad = rng.choice(["status", "priority", "qty", "region", "tags", "date"])
        if bad == "status":
            rec["status"] = "lost"
        elif bad == "priority":
            rec["priority"] = True
        elif bad == "qty":
            rec["items"][0]["qty"] = 0
        elif bad == "region":
            rec["ship_to"]["region"] = "antarctica"
        elif bad == "tags":
            rec["tags"] = ["gift", "GIFT"]
        else:
            rec["placed_on"] = "2026-02-30"
    return rec


def make_records(n: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    return [make_record(rng) for _ in range(n)]
