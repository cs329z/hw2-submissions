#!/bin/bash
# Reference solution: the whole pipeline, written from
# scratch from FEATURE_SPEC.md and the surviving sample output. The rule
# (ground truth, also written out in tests/reference.py):
#   The previous-day feature is the total value of events in the same
#       local hour on the previous LOCAL day (calendar days, not 24 hours).
#       The local hour is the hour as written in the timestamp. If that
#       hour does not exist on the previous day, the first local hour that
#       exists after it on that day is used instead. If that hour occurs
#       more than once on the previous day, the total is divided by the
#       number of occurrences.
# There was no starter code to patch: this writes the complete pipeline
# package, runnable as `python -m pipeline --data <dir> --out <file>`.
set -euo pipefail
cd /app

mkdir -p pipeline

cat > pipeline/__init__.py <<'EOF'
"""Hourly demand-feature pipeline for the retail forecasting model."""
EOF

cat > pipeline/loaders.py <<'EOF'
"""Read the raw CSV exports into typed records."""

import csv
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path


# City names as they appear in stores.csv -> IANA timezones. Hidden only.
CITY_TIMEZONES = {"New York": "America/New_York", "Berlin": "Europe/Berlin"}


@dataclass(frozen=True)
class Store:
    store_id: str
    city: str  # e.g. "New York"


@dataclass(frozen=True)
class Event:
    event_id: str
    store_id: str
    local_timestamp: datetime  # naive, store-local wall time
    value: Decimal  # in USD


@dataclass
class Dataset:
    stores: dict[str, Store]
    events: list[Event]  # in file order


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def load_dataset(data_dir: Path) -> Dataset:
    stores = {
        r["store_id"]: Store(r["store_id"], r["city"])
        for r in _rows(data_dir / "stores.csv")
    }
    events = [
        Event(
            r["event_id"],
            r["store_id"],
            datetime.fromisoformat(r["local_timestamp"]),
            Decimal(r["value_usd"]),
        )
        for r in _rows(data_dir / "events.csv")
    ]
    return Dataset(stores, events)
EOF

cat > pipeline/features.py <<'EOF'
"""Previous-day features: totals per (store, local date, local hour)."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from .loaders import Dataset, Event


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


def hourly_totals(dataset: Dataset) -> dict[tuple, Decimal]:
    """Total value of events in each (store, local date, local hour)."""
    totals: dict[tuple, Decimal] = {}
    for e in dataset.events:
        key = (e.store_id, e.local_timestamp.date(), e.local_timestamp.hour)
        totals[key] = totals.get(key, Decimal("0")) + e.value
    return totals


def prev_day_same_hour_total(
    event: Event, totals: dict[tuple, Decimal], tz: ZoneInfo
) -> Decimal:
    """Total value of events in the same local hour on the previous local day.

    Calendar days, not 24-hour periods: the previous local day is the date
    one day earlier, at the same local hour, the hour as written in the
    timestamp. If that hour does not exist on the previous day, the first
    local hour that exists after it on that day is used instead. If that
    hour occurs more than once on the previous day, the total is divided
    by the number of occurrences.
    """
    prev_date = event.local_timestamp.date() - timedelta(days=1)
    hour = event.local_timestamp.hour
    while hour <= 23 and classify_local(
        datetime(prev_date.year, prev_date.month, prev_date.day, hour), tz
    ) == "nonexistent":
        hour += 1
    if hour > 23:
        return Decimal("0")
    occurrences = (
        2
        if classify_local(
            datetime(prev_date.year, prev_date.month, prev_date.day, hour), tz
        )
        == "ambiguous"
        else 1
    )
    return totals.get((event.store_id, prev_date, hour), Decimal("0")) / occurrences
EOF

cat > pipeline/report.py <<'EOF'
"""Enrich each event with its previous-day feature."""

import csv
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from .features import hourly_totals, prev_day_same_hour_total
from .loaders import CITY_TIMEZONES, Dataset

CENT = Decimal("0.01")


def _to_cents(amount: Decimal) -> Decimal:
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def build_enriched(dataset: Dataset) -> list[dict]:
    """One enriched row per event, sorted by event_id."""
    zones = {
        sid: ZoneInfo(CITY_TIMEZONES[store.city])
        for sid, store in dataset.stores.items()
    }
    totals = hourly_totals(dataset)
    rows = []
    for e in sorted(dataset.events, key=lambda ev: ev.event_id):
        prev_total = prev_day_same_hour_total(e, totals, zones[e.store_id])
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
EOF

cat > pipeline/__main__.py <<'EOF'
"""Command-line entry point.

Usage (from /app):
    python -m pipeline --data data --out enriched.csv
"""

import argparse
from pathlib import Path

from .loaders import load_dataset
from .report import build_enriched, write_enriched


def main() -> None:
    parser = argparse.ArgumentParser(description="Enrich store events for the demand model.")
    parser.add_argument("--data", required=True, type=Path, help="directory containing the input CSVs")
    parser.add_argument("--out", required=True, type=Path, help="where to write the enriched CSV")
    args = parser.parse_args()

    dataset = load_dataset(args.data)
    write_enriched(build_enriched(dataset), args.out)


if __name__ == "__main__":
    main()
EOF
