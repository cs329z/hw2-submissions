"""Turn raw processor webhook deliveries into dated accounting transactions."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Iterable
from zoneinfo import ZoneInfo

LA_TZ = ZoneInfo("America/Los_Angeles")

# Webhook types that have accounting effect (Policy 1.2).
ACCOUNTING_TYPES = {
    "charge.succeeded",
    "refund.succeeded",
    "dispute.lost",
    "credit_note.issued",
    "service.extended",
}


@dataclass(frozen=True)
class Transaction:
    type: str
    idempotency_key: str
    invoice_id: str
    currency: str
    amount_minor: int
    occurred_at: str
    day: date
    line_id: str | None = None  # credit notes and extensions only
    new_service_end: date | None = None  # extensions only


def local_day(occurred_at: str) -> date:
    """Calendar date of a UTC timestamp in Los Angeles time (Policy 2.1)."""
    return datetime.fromisoformat(occurred_at).astimezone(LA_TZ).date()


def transactions(events: Iterable[dict]) -> list[Transaction]:
    """Live, de-duplicated, accounting-relevant transactions in time order (Policy 1.3, 1.4, 1.5)."""
    earliest_by_key: dict[str, tuple[str, str, dict]] = {}
    for event in events:
        # Rule 1.3: Events with livemode equal to false are test transactions. Drop before 1.4.
        if not event.get("livemode", True):
            continue
        ik = event["idempotency_key"]
        order_key = (event["occurred_at"], event["event_id"])
        current = earliest_by_key.get(ik)
        if current is None or order_key < (current[0], current[1]):
            earliest_by_key[ik] = (order_key[0], order_key[1], event)

    # Sort counted events by occurred_at, then event_id (Rule 1.5)
    chosen = [item[2] for item in earliest_by_key.values()]
    chosen.sort(key=lambda e: (e["occurred_at"], e["event_id"]))

    result = []
    for e in chosen:
        etype = e["type"]
        if etype not in ACCOUNTING_TYPES:
            continue
        amount = int(e.get("amount_minor", 0))
        new_end = date.fromisoformat(e["new_service_end"]) if "new_service_end" in e else None
        result.append(
            Transaction(
                type=etype,
                idempotency_key=e["idempotency_key"],
                invoice_id=e["invoice_id"],
                currency=e["currency"],
                amount_minor=amount,
                occurred_at=e["occurred_at"],
                day=local_day(e["occurred_at"]),
                line_id=e.get("line_id"),
                new_service_end=new_end,
            )
        )
    return result
