"""Turn raw processor webhook deliveries into dated accounting transactions."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

PACIFIC = timezone(timedelta(hours=-7))

# Webhook type -> accounting kind; types not listed have no accounting effect.
KIND_BY_TYPE = {
    "charge.succeeded": "charge",
    "refund.succeeded": "refund",
    "dispute.lost": "refund",
}


@dataclass(frozen=True)
class Transaction:
    kind: str
    key: str
    invoice_id: str
    currency: str
    amount_minor: int
    occurred_at: str
    day: date
    line_id: str | None = None  # credit notes and extensions only
    new_service_end: date | None = None  # extensions only


def local_day(occurred_at: str) -> date:
    """Calendar date of a UTC timestamp in Pacific time."""
    return datetime.fromisoformat(occurred_at.replace("Z", "+00:00")).astimezone(PACIFIC).date()


def transactions(events: list[dict]) -> list[Transaction]:
    """Live, de-duplicated, accounting-relevant transactions in time order."""
    chosen: dict[str, dict] = {}
    for event in events:
        if not event["livemode"]:
            continue
        key = event["event_id"]
        current = chosen.get(key)
        if current is None or (event["occurred_at"], event["event_id"]) > (current["occurred_at"], current["event_id"]):
            chosen[key] = event
    result = []
    charged: dict[str, int] = {}
    for event in sorted(chosen.values(), key=lambda e: (e["occurred_at"], e["event_id"])):
        kind = KIND_BY_TYPE.get(event["type"])
        if kind is None:
            continue
        amount = int(event["amount_minor"])
        if kind == "charge":
            charged.setdefault(event["invoice_id"], amount)
        elif event["type"] == "dispute.lost":
            # A lost dispute claws back the original charge.
            amount = charged.get(event["invoice_id"], amount)
        result.append(Transaction(kind, event["idempotency_key"], event["invoice_id"], event["currency"], amount,
                                  event["occurred_at"], local_day(event["occurred_at"]), event.get("line_id"),
                                  date.fromisoformat(event["new_service_end"]) if "new_service_end" in event else None))
    return result
