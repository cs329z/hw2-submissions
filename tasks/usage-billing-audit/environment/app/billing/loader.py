"""Load billing inputs from a data directory."""

from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path


def parse_ts(value: str) -> datetime:
    # Timestamps look like 2026-10-14T09:30:00-07:00. We only need the date
    # and time for bucketing, so ignore the offset.
    return datetime.fromisoformat(value.strip()[:19])


def load_events(path: Path) -> list[dict]:
    events = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            events.append(
                {
                    "event_id": row["event_id"].strip(),
                    "customer_id": row["customer_id"].strip(),
                    "timestamp": parse_ts(row["timestamp"]),
                    "metric": row["metric"].strip(),
                    "quantity": float(row["quantity"]),
                    "corrects_event_id": (row.get("corrects_event_id") or "").strip() or None,
                }
            )
    return events


def load_customers(path: Path) -> list[dict]:
    customers = json.loads(Path(path).read_text())
    for c in customers:
        c["created_at"] = parse_ts(c["created_at"])
        for entry in c["plan_history"]:
            entry["effective"] = parse_ts(entry["effective"])
    return customers


def load_pricing(path: Path) -> dict:
    return json.loads(Path(path).read_text())


def load_all(data_dir: Path) -> tuple[list[dict], list[dict], dict]:
    data_dir = Path(data_dir)
    return (
        load_events(data_dir / "events.csv"),
        load_customers(data_dir / "customers.json"),
        load_pricing(data_dir / "pricing.json"),
    )
