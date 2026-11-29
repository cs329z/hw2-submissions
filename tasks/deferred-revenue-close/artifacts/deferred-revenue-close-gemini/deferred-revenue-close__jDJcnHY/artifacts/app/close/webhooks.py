"""Turn raw processor webhook deliveries into dated accounting transactions."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

LA = ZoneInfo("America/Los_Angeles")

ACCOUNTING_TYPES = {
    "charge.succeeded",
    "refund.succeeded",
    "dispute.lost",
    "credit_note.issued",
    "service.extended",
}


@dataclass(slots=True, frozen=True)
class Transaction:
    kind: str
    event_id: str
    idempotency_key: str
    invoice_id: str
    currency: str
    amount_minor: int
    occurred_at: str
    day: date
    line_id: str | None = None
    new_service_end: date | None = None


def local_day(occurred_at: str) -> date:
    """Calendar date of a UTC timestamp in Pacific time observing DST."""
    return datetime.fromisoformat(occurred_at.replace("Z", "+00:00")).astimezone(LA).date()


def read_transactions(data_dir: Path) -> list[Transaction]:
    """Live, de-duplicated, accounting-relevant transactions in time order."""
    earliest: dict[str, dict] = {}
    with (data_dir / "events.jsonl").open() as f:
        for line in f:
            if not line.strip():
                continue
            event = json.loads(line)
            if not event.get("livemode"):
                continue
            if event.get("type") not in ACCOUNTING_TYPES:
                continue
            key = event["idempotency_key"]
            cur = earliest.get(key)
            if cur is None or (event["occurred_at"], event["event_id"]) < (cur["occurred_at"], cur["event_id"]):
                earliest[key] = event

    raw_sorted = sorted(earliest.values(), key=lambda e: (e["occurred_at"], e["event_id"]))
    del earliest

    result: list[Transaction] = []
    for e in raw_sorted:
        occurred_at = e["occurred_at"]
        d = local_day(occurred_at)
        new_end = date.fromisoformat(e["new_service_end"]) if e.get("new_service_end") else None
        result.append(
            Transaction(
                kind=e["type"],
                event_id=e["event_id"],
                idempotency_key=e["idempotency_key"],
                invoice_id=e["invoice_id"],
                currency=e["currency"],
                amount_minor=int(e["amount_minor"]),
                occurred_at=occurred_at,
                day=d,
                line_id=e.get("line_id"),
                new_service_end=new_end,
            )
        )
    return result
