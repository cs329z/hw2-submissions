"""Independent reference implementation.

Ground truth (clean input: no local timestamp that never occurs; a local
time that occurs twice appears once per occurrence, and the file is in
chronological order by the event's instant):
  The previous-day feature is the total value of events in the same
      local hour on the previous LOCAL day (calendar days, not 24 hours).
      The local hour is the hour as written in the timestamp. If that
      hour does not exist on the previous day, the first local hour that
      exists after it on that day is used instead. If that hour occurs
      more than once on the previous day, the total is divided by the
      number of occurrences.

"Does this hour exist?" and "how many times does it occur?" are decided
from the store timezone (zoneinfo round-trip: fold=0 vs fold=1 offsets),
not from the data and not from file order. The reference does not output
any converted timestamp and needs no file-order disambiguation.

Used by tests/generate_data.py to produce expected.csv, and as the oracle
logic the verifier's expected reports are checked against. The agent never
sees this file.
"""

import csv
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from zoneinfo import ZoneInfo

CENT = Decimal("0.01")

# City names as they appear in stores.csv -> IANA timezones. Hidden only;
# the agent sees the city, never this map.
CITY_TIMEZONES = {"New York": "America/New_York", "Berlin": "Europe/Berlin"}


@dataclass(frozen=True)
class Event:
    event_id: str
    store_id: str
    local_timestamp: datetime  # naive, store-local wall time
    value: Decimal


def _roundtrips(naive: datetime, tz: ZoneInfo, fold: int) -> bool:
    """True if attaching `tz` with this fold maps back to the same wall time."""
    aware = naive.replace(tzinfo=tz, fold=fold)
    back = aware.astimezone(timezone.utc).astimezone(tz).replace(tzinfo=None)
    return back == naive


def classify_local(naive: datetime, tz: ZoneInfo) -> str:
    """'normal', 'ambiguous' (occurs twice), or 'nonexistent' (does not occur)."""
    off0 = naive.replace(tzinfo=tz, fold=0).utcoffset()
    off1 = naive.replace(tzinfo=tz, fold=1).utcoffset()
    if off0 == off1:
        return "normal"
    if _roundtrips(naive, tz, 0) or _roundtrips(naive, tz, 1):
        return "ambiguous"
    return "nonexistent"


def _to_cents(amount: Decimal) -> Decimal:
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def compute_enriched(events: list[Event], stores: dict[str, str]) -> list[dict]:
    """One enriched row per event, sorted by event_id."""
    zones = {sid: ZoneInfo(name) for sid, name in stores.items()}

    # Totals per (store, local date, local hour), hour as written.
    totals: dict[tuple, Decimal] = {}
    for e in events:
        key = (e.store_id, e.local_timestamp.date(), e.local_timestamp.hour)
        totals[key] = totals.get(key, Decimal("0")) + e.value

    rows = []
    for e in sorted(events, key=lambda ev: ev.event_id):
        tz = zones[e.store_id]
        prev_date = e.local_timestamp.date() - timedelta(days=1)
        hour = e.local_timestamp.hour
        # If the hour does not exist on the previous day, use the first
        # local hour that exists after it on that day.
        while hour <= 23 and classify_local(
            datetime(prev_date.year, prev_date.month, prev_date.day, hour), tz
        ) == "nonexistent":
            hour += 1
        if hour > 23:
            prev_total = Decimal("0")
        else:
            # If the hour occurs more than once on the previous day, divide
            # the total across its occurrences.
            occ = (
                2
                if classify_local(
                    datetime(prev_date.year, prev_date.month, prev_date.day, hour), tz
                )
                == "ambiguous"
                else 1
            )
            raw = totals.get((e.store_id, prev_date, hour), Decimal("0"))
            prev_total = raw / occ
            if occ > 1:
                assert prev_total == prev_total.quantize(CENT), (
                    f"halved total {raw} / {occ} is not exact to cents"
                )
        rows.append(
            {
                "event_id": e.event_id,
                "store_id": e.store_id,
                "prev_day_same_hour_total_usd": f"{_to_cents(prev_total):.2f}",
            }
        )
    return rows


def write_enriched(rows: list[dict], out_path: Path) -> None:
    with out_path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "event_id",
                "store_id",
                "prev_day_same_hour_total_usd",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)


def load_events(path: Path) -> list[Event]:
    with path.open(newline="") as f:
        return [
            Event(
                r["event_id"],
                r["store_id"],
                datetime.fromisoformat(r["local_timestamp"]),
                Decimal(r["value_usd"]),
            )
            for r in csv.DictReader(f)
        ]


def load_stores(path: Path) -> dict[str, str]:
    with path.open(newline="") as f:
        return {r["store_id"]: CITY_TIMEZONES[r["city"]] for r in csv.DictReader(f)}
