"""Turn raw processor webhook deliveries into dated accounting transactions."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
import zoneinfo

LA_TZ = zoneinfo.ZoneInfo("America/Los_Angeles")

ACCOUNTING_EVENT_TYPES = {
    "charge.succeeded",
    "refund.succeeded",
    "dispute.lost",
    "credit_note.issued",
    "service.extended",
}


@dataclass(frozen=True)
class Transaction:
    kind: str  # "charge.succeeded", "refund.succeeded", "dispute.lost", "credit_note.issued", "service.extended"
    key: str
    invoice_id: str
    currency: str
    amount_minor: int
    occurred_at: str
    day: date
    line_id: str | None = None  # credit notes and extensions only
    new_service_end: date | None = None  # extensions only


def local_day(occurred_at: str) -> date:
    """Calendar date of a UTC timestamp in America/Los_Angeles time."""
    dt = datetime.fromisoformat(occurred_at.replace("Z", "+00:00"))
    return dt.astimezone(LA_TZ).date()


def read_transactions(data_dir: Path) -> list[Transaction]:
    """Read events.jsonl, filter livemode, dedup by idempotency_key, and return in chronological order."""
    dedup: dict[str, dict] = {}
    with (data_dir / "events.jsonl").open() as f:
        for line in f:
            if not line.strip():
                continue
            e = json.loads(line)
            # Rule 1.3: Ignore non-livemode events entirely and drop them before rule 1.4
            if not e.get("livemode"):
                continue
            ik = e["idempotency_key"]
            occ = e["occurred_at"]
            eid = e["event_id"]
            cur = dedup.get(ik)
            # Rule 1.4: Earliest delivery (smallest occurred_at, then smallest event_id)
            if cur is None or (occ, eid) < (cur["occurred_at"], cur["event_id"]):
                dedup[ik] = e

    # Rule 1.5: Apply counted events in order of occurred_at, then event_id
    counted_events = sorted(dedup.values(), key=lambda x: (x["occurred_at"], x["event_id"]))

    result: list[Transaction] = []
    for e in counted_events:
        etype = e["type"]
        if etype not in ACCOUNTING_EVENT_TYPES:
            continue
        new_se = date.fromisoformat(e["new_service_end"]) if "new_service_end" in e else None
        result.append(
            Transaction(
                kind=etype,
                key=e["idempotency_key"],
                invoice_id=e["invoice_id"],
                currency=e["currency"],
                amount_minor=int(e.get("amount_minor", 0)),
                occurred_at=e["occurred_at"],
                day=local_day(e["occurred_at"]),
                line_id=e.get("line_id"),
                new_service_end=new_se,
            )
        )
    return result
