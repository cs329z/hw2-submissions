"""Turn raw processor webhook deliveries into dated accounting transactions."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Iterable
from zoneinfo import ZoneInfo

PACIFIC = ZoneInfo("America/Los_Angeles")

ACCOUNTING_TYPES = {
    "charge.succeeded",
    "refund.succeeded",
    "dispute.lost",
    "credit_note.issued",
    "service.extended",
}


@dataclass(frozen=True, slots=True)
class Transaction:
    kind: str  # "charge", "refund", "credit_note", "service_extended"
    key: str
    event_id: str
    occurred_at: str
    day: date
    invoice_id: str | None
    currency: str | None
    amount_minor: int
    line_id: str | None = None
    new_service_end: date | None = None


def local_day(occurred_at: str) -> date:
    """Calendar date of a UTC timestamp in Pacific time."""
    return datetime.fromisoformat(occurred_at).astimezone(PACIFIC).date()


def transactions(events: Iterable[dict]) -> list[Transaction]:
    """Live, de-duplicated, accounting-relevant transactions in time order."""
    # Deduplicate by idempotency_key: earliest occurred_at, then earliest event_id
    earliest: dict[str, dict] = {}
    for event in events:
        if not event.get("livemode"):
            continue
        key = event["idempotency_key"]
        order = (event["occurred_at"], event["event_id"])
        curr = earliest.get(key)
        if curr is None or order < (curr["occurred_at"], curr["event_id"]):
            earliest[key] = event

    counted = [e for e in earliest.values() if e.get("type") in ACCOUNTING_TYPES]
    del earliest
    counted.sort(key=lambda e: (e["occurred_at"], e["event_id"]))

    result: list[Transaction] = []
    for e in counted:
        t_type = e["type"]
        if t_type == "charge.succeeded":
            kind = "charge"
        elif t_type in ("refund.succeeded", "dispute.lost"):
            kind = "refund"
        elif t_type == "credit_note.issued":
            kind = "credit_note"
        elif t_type == "service.extended":
            kind = "service_extended"
        else:
            continue

        result.append(
            Transaction(
                kind=kind,
                key=e["idempotency_key"],
                event_id=e["event_id"],
                occurred_at=e["occurred_at"],
                day=local_day(e["occurred_at"]),
                invoice_id=e.get("invoice_id"),
                currency=e.get("currency"),
                amount_minor=int(e.get("amount_minor", 0)),
                line_id=e.get("line_id"),
                new_service_end=date.fromisoformat(e["new_service_end"]) if e.get("new_service_end") else None,
            )
        )
    return result
