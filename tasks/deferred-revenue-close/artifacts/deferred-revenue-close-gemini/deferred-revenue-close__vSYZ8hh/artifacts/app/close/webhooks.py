"""Turn raw processor webhook deliveries into dated accounting transactions."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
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
    type: str
    idempotency_key: str
    event_id: str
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


def transactions(source: list[dict] | Path, max_day: date | None = None) -> list[Transaction]:
    """Live, de-duplicated, accounting-relevant transactions in time order."""
    chosen: dict[str, tuple[tuple[str, str], str, str, str, int, str | None, str | None]] = {}

    def process_event(ev: dict) -> None:
        if not ev.get("livemode"):
            return
        ik = ev["idempotency_key"]
        sort_key = (ev["occurred_at"], ev["event_id"])
        curr = chosen.get(ik)
        if curr is None or sort_key < curr[0]:
            chosen[ik] = (
                sort_key,
                ev["type"],
                ev["invoice_id"],
                ev["currency"],
                int(ev.get("amount_minor", 0)),
                ev.get("line_id"),
                ev.get("new_service_end"),
            )

    if isinstance(source, Path):
        file_path = source / "events.jsonl" if source.is_dir() else source
        with file_path.open() as f:
            for line in f:
                if line.strip():
                    process_event(json.loads(line))
    else:
        for ev in source:
            process_event(ev)

    result: list[Transaction] = []
    for sort_key, etype, inv_id, curr, amt_minor, line_id, new_end in chosen.values():
        if etype not in ACCOUNTING_TYPES:
            continue
        occurred_at, event_id = sort_key
        d = local_day(occurred_at)
        if max_day is not None and d > max_day:
            continue
        result.append(
            Transaction(
                type=etype,
                idempotency_key="",
                event_id=event_id,
                invoice_id=inv_id,
                currency=curr,
                amount_minor=amt_minor,
                occurred_at=occurred_at,
                day=d,
                line_id=line_id,
                new_service_end=date.fromisoformat(new_end) if new_end else None,
            )
        )

    del chosen
    result.sort(key=lambda t: (t.occurred_at, t.event_id))
    return result
