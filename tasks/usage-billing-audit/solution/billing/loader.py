"""Load billing inputs from a data directory."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path


def parse_ts(value: str) -> datetime:
    """Parse an ISO 8601 timestamp with an offset and convert it to UTC."""
    value = value.strip()
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError(f"timestamp has no UTC offset: {value!r}")
    return dt.astimezone(timezone.utc)


def load_events(path: Path) -> list[dict]:
    """Read events.csv, keeping only the first row for each event_id."""
    events = []
    seen: set[str] = set()
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            event_id = row["event_id"].strip()
            if event_id in seen:
                continue
            seen.add(event_id)
            events.append(
                {
                    "event_id": event_id,
                    "customer_id": row["customer_id"].strip(),
                    "timestamp": parse_ts(row["timestamp"]),
                    "metric": row["metric"].strip(),
                    "quantity": Decimal(row["quantity"].strip()),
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
        c["plan_history"].sort(key=lambda e: e["effective"])
    return customers


def load_pricing(path: Path) -> dict:
    return json.loads(Path(path).read_text())


def load_credits(path: Path) -> list[dict]:
    credits = json.loads(Path(path).read_text())
    for c in credits:
        c["granted_at"] = parse_ts(c["granted_at"])
        c["expires_at"] = parse_ts(c["expires_at"])
        c["amount_cents"] = int(c["amount_cents"])
    return credits


def load_all(data_dir: Path) -> tuple[list[dict], list[dict], dict, list[dict]]:
    data_dir = Path(data_dir)
    return (
        load_events(data_dir / "events.csv"),
        load_customers(data_dir / "customers.json"),
        load_pricing(data_dir / "pricing.json"),
        load_credits(data_dir / "credits.json"),
    )
