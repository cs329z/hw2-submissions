"""Generate the visible sample and the four hidden datasets.

Clean input: no local timestamp that never occurs is ever generated, and
the file is in chronological order by the event's instant (event IDs are
assigned in that order). A local time that occurs twice is generated once
per occurrence: the rows sharing one local timestamp are the two
occurrences. Values in an hour that occurs twice are even cents, so
halving the total is exact.

The output enriched.csv has only three columns (event_id, store_id,
prev_day_same_hour_total_usd); there is no converted-timestamp column.

Visible (March-November 2026, the past year's exports, ~4,600 events):
shows the previous-day rule for New York only -- several rows on Mar 9
02:xx (whose previous day Mar 8 has no 02:xx) and several rows on Nov 2
01:xx (whose previous day Nov 1 has 01:xx twice). Berlin's corresponding
day-after hours (Mar 30 02:xx, Oct 26 02:xx) have zero rows
here, so the rule is never demonstrated for Berlin in the visible sample,
even though Berlin's Mar 29 and Oct 25 days are present. Summer months
are included as a control.
Hidden:
  spring  Mar-Apr 2026, includes Mar 8-9 (NYC) and Mar 29-30 (BER).
  autumn  Oct-Nov 2026, includes Oct 25-26 (BER) and Nov 1-2 (NYC).
  summer  Jun-Jul 2026, no shifts (control).
  full_year  all of 2026, all shifts.
Deterministic (fixed seeds). Run from the task root:
    python3 tests/generate_data.py
"""

import csv
import random
import sys
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reference import (  # noqa: E402
    Event,
    classify_local,
    compute_enriched,
    write_enriched,
)

TASK_ROOT = Path(__file__).resolve().parent.parent
STORES = {"NYC": "America/New_York", "BER": "Europe/Berlin"}
# What stores.csv actually emits: city names only. The timezone map above
# is internal generation logic; the agent never sees it.
STORE_CITIES = {"NYC": "New York", "BER": "Berlin"}

# (store, local date, hour) where the hour never occurs: never generated.
GAP_WINDOWS = {
    ("NYC", date(2026, 3, 8), 2),
    ("BER", date(2026, 3, 29), 2),
}
# (store, local date, hour) where the hour occurs twice: generated only by
# the fold injector below, once per occurrence.
FOLD_WINDOWS = {
    ("NYC", date(2026, 11, 1), 1),
    ("BER", date(2026, 10, 25), 2),
}
# Berlin day-after hours that must be absent from the visible sample: the
# day after Berlin's gap day (Mar 30 02:xx) and the day after Berlin's
# fold day (Oct 26 02:xx, the repeated hour). Oct 26 01:xx is an ordinary
# hour for Berlin (01:xx occurs once on Oct 25) and is not excluded.
VISIBLE_EXCLUDE = frozenset(
    {
        ("BER", date(2026, 3, 30), 2),
        ("BER", date(2026, 10, 26), 2),
    }
)


def _value(rng: random.Random, even: bool = False) -> Decimal:
    if even:
        return Decimal(rng.randint(250, 12500) * 2) / 100
    return Decimal(rng.randint(500, 25000)) / 100


def _random_row(
    rng: random.Random, start: date, end: date, exclude: frozenset
) -> dict:
    while True:
        day = start + timedelta(days=rng.randrange((end - start).days + 1))
        store = rng.choice(list(STORES))
        hour = rng.randrange(24)
        if (
            (store, day, hour) in GAP_WINDOWS
            or (store, day, hour) in FOLD_WINDOWS
            or (store, day, hour) in exclude
        ):
            continue
        ts = datetime(day.year, day.month, day.day, hour, rng.randrange(60))
        return {"store": store, "ts": ts, "value": _value(rng), "occ": 0}


def _plain_rows(
    rng: random.Random, store: str, day: date, hour: int, n: int
) -> list[dict]:
    return [
        {
            "store": store,
            "ts": datetime(day.year, day.month, day.day, hour, rng.randrange(60)),
            "value": _value(rng),
            "occ": 0,
        }
        for _ in range(n)
    ]


def _fold_rows(
    rng: random.Random, store: str, day: date, hour: int, n_minutes: int, n_dup: int
) -> list[dict]:
    """Events in an hour that occurs twice: each chosen minute gets one row
    (first occurrence) and `n_dup` of the minutes get a second row with the
    same local timestamp (second occurrence). Values are even cents."""
    minutes = rng.sample(range(60), n_minutes)
    dups = set(rng.sample(minutes, n_dup))
    rows = []
    for m in minutes:
        rows.append(
            {
                "store": store,
                "ts": datetime(day.year, day.month, day.day, hour, m),
                "value": _value(rng, even=True),
                "occ": 0,
            }
        )
        if m in dups:
            rows.append(
                {
                    "store": store,
                    "ts": datetime(day.year, day.month, day.day, hour, m),
                    "value": _value(rng, even=True),
                    "occ": 1,
                }
            )
    return rows


def _row_utc(row: dict) -> datetime:
    tz = ZoneInfo(STORES[row["store"]])
    return row["ts"].replace(tzinfo=tz, fold=row["occ"]).astimezone(timezone.utc)


def _write_events(rows: list[dict], path: Path) -> None:
    with path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["event_id", "store_id", "local_timestamp", "value_usd"])
        for r in rows:
            writer.writerow(
                [
                    r["event_id"],
                    r["store"],
                    r["ts"].strftime("%Y-%m-%dT%H:%M"),
                    f"{r['value']:.2f}",
                ]
            )


def _write_stores(path: Path) -> None:
    with path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["store_id", "city"])
        for store_id in sorted(STORE_CITIES):
            writer.writerow([store_id, STORE_CITIES[store_id]])


def make_dataset(
    out_dir: Path,
    start: date,
    end: date,
    n_random: int,
    seed: int,
    injections: list[tuple],
    exclude: frozenset = frozenset(),
) -> dict:
    rng = random.Random(seed)
    rows = [_random_row(rng, start, end, exclude) for _ in range(n_random)]
    for inj in injections:
        kind, store, day, hour = inj[0], inj[1], inj[2], inj[3]
        if kind == "plain":
            rows += _plain_rows(rng, store, day, hour, inj[4])
        elif kind == "fold":
            rows += _fold_rows(rng, store, day, hour, inj[4], inj[5])
        else:
            raise ValueError(f"unknown injection kind {kind}")

    # Chronological (UTC) order; event IDs are assigned in that order.
    for r in rows:
        r["utc"] = _row_utc(r)
    rows.sort(key=lambda r: (r["utc"], r["store"], r["ts"], r["occ"]))
    assert all(
        rows[i]["utc"] <= rows[i + 1]["utc"] for i in range(len(rows) - 1)
    ), "file is not in UTC order"
    for i, r in enumerate(rows, 1):
        r["event_id"] = f"E{i:06d}"

    out_dir.mkdir(parents=True, exist_ok=True)
    _write_events(rows, out_dir / "events.csv")
    _write_stores(out_dir / "stores.csv")

    events = [Event(r["event_id"], r["store"], r["ts"], r["value"]) for r in rows]
    enriched = compute_enriched(events, STORES)
    write_enriched(enriched, out_dir / "expected.csv")

    # Shape stats.
    zones = {sid: ZoneInfo(name) for sid, name in STORES.items()}
    counts = {"ambiguous": 0, "nonexistent": 0}
    by_key: dict[tuple, int] = {}
    for r in rows:
        kind = classify_local(r["ts"], zones[r["store"]])
        if kind in counts:
            counts[kind] += 1
        key = (r["store"], r["ts"].date(), r["ts"].hour)
        by_key[key] = by_key.get(key, 0) + 1
    # Every hour that occurs twice must sum to an even number of cents.
    for store, day, hour in FOLD_WINDOWS:
        total_cents = sum(
            int(r["value"] * 100)
            for r in rows
            if (r["store"], r["ts"].date(), r["ts"].hour) == (store, day, hour)
        )
        assert total_cents % 2 == 0, f"fold-hour total not even: {store} {day} {hour}"
    return {"total": len(rows), **counts, "by_key": by_key}


def _count(stats: dict, store: str, day: date, hour: int) -> int:
    return stats["by_key"].get((store, day, hour), 0)


def _apply_missing_values(visible_dir: Path) -> None:
    """A small share of the sample output values are missing and show as 0.00.

    One of them falls on a shift day and the rest are picked at random.
    """
    path = visible_dir / "expected.csv"
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        if row["event_id"] == "E000130":
            row["prev_day_same_hour_total_usd"] = "0.00"
    pool = [
        row["event_id"]
        for row in rows
        if row["event_id"] != "E000130"
        and row["prev_day_same_hour_total_usd"] != "0.00"
    ]
    picked = set(sorted(random.Random(42).sample(pool, 9))[:4])
    picked.add("E000130")
    for row in rows:
        if row["event_id"] in picked:
            row["prev_day_same_hour_total_usd"] = "0.00"
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["event_id", "store_id", "prev_day_same_hour_total_usd"],
        )
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    spring_inj = [
        ("plain", "NYC", date(2026, 3, 9), 2, 12),
        ("plain", "NYC", date(2026, 3, 8), 3, 10),
        ("plain", "BER", date(2026, 3, 30), 2, 12),
        ("plain", "BER", date(2026, 3, 29), 3, 10),
    ]
    autumn_inj = [
        ("plain", "NYC", date(2026, 11, 2), 1, 12),
        ("fold", "NYC", date(2026, 11, 1), 1, 8, 4),
        ("plain", "BER", date(2026, 10, 26), 1, 12),
        ("plain", "BER", date(2026, 10, 26), 2, 12),
        ("fold", "BER", date(2026, 10, 25), 2, 8, 4),
        ("plain", "BER", date(2026, 10, 25), 1, 8),
    ]
    specs = [
        # name, out_dir, start, end, n_random, seed, injections, exclude
        (
            "visible",
            TASK_ROOT / "environment" / "data",
            date(2026, 3, 1),
            date(2026, 11, 30),
            4500,
            11,
            [
                ("plain", "NYC", date(2026, 3, 9), 2, 12),
                ("plain", "NYC", date(2026, 3, 8), 3, 10),
                ("plain", "NYC", date(2026, 11, 2), 1, 12),
                ("fold", "NYC", date(2026, 11, 1), 1, 8, 4),
                ("fold", "BER", date(2026, 10, 25), 2, 8, 4),
                ("plain", "BER", date(2026, 3, 29), 3, 6),
            ],
            VISIBLE_EXCLUDE,
        ),
        (
            "spring",
            TASK_ROOT / "tests" / "hidden" / "spring",
            date(2026, 3, 1),
            date(2026, 4, 30),
            6000,
            21,
            spring_inj,
            frozenset(),
        ),
        (
            "autumn",
            TASK_ROOT / "tests" / "hidden" / "autumn",
            date(2026, 10, 1),
            date(2026, 11, 30),
            6000,
            31,
            autumn_inj,
            frozenset(),
        ),
        (
            "summer",
            TASK_ROOT / "tests" / "hidden" / "summer",
            date(2026, 6, 1),
            date(2026, 7, 31),
            5000,
            41,
            [],
            frozenset(),
        ),
        (
            "full_year",
            TASK_ROOT / "tests" / "hidden" / "full_year",
            date(2026, 1, 1),
            date(2026, 12, 31),
            20000,
            51,
            spring_inj + autumn_inj,
            frozenset(),
        ),
    ]
    results = {}
    for name, out_dir, start, end, n, seed, inj, excl in specs:
        stats = make_dataset(out_dir, start, end, n, seed, inj, excl)
        results[name] = stats
        print(
            f"{name:10s} events={stats['total']:6d} "
            f"ambiguous={stats['ambiguous']:4d} nonexistent={stats['nonexistent']:4d}"
        )

    # A small share of the visible sample output values are missing.
    _apply_missing_values(TASK_ROOT / "environment" / "data")

    vis = results["visible"]
    assert vis["nonexistent"] == 0, "visible must have no nonexistent events"
    assert _count(vis, "BER", date(2026, 3, 30), 2) == 0, "visible: BER Mar 30 02:xx must be absent"
    assert _count(vis, "BER", date(2026, 10, 26), 2) == 0, "visible: BER Oct 26 02:xx must be absent"
    assert _count(vis, "NYC", date(2026, 3, 9), 2) >= 8, "visible needs several NYC Mar 9 02:xx rows"
    assert _count(vis, "NYC", date(2026, 11, 2), 1) >= 8, "visible needs several NYC Nov 2 01:xx rows"

    spr = results["spring"]
    assert spr["nonexistent"] == 0
    assert _count(spr, "BER", date(2026, 3, 30), 2) >= 8, "spring needs BER Mar 30 02:xx rows"
    assert _count(spr, "NYC", date(2026, 3, 9), 2) >= 8, "spring needs NYC Mar 9 02:xx rows"

    aut = results["autumn"]
    assert aut["nonexistent"] == 0
    assert _count(aut, "BER", date(2026, 10, 26), 1) >= 8, "autumn needs BER Oct 26 01:xx rows"
    assert _count(aut, "BER", date(2026, 10, 26), 2) >= 8, "autumn needs BER Oct 26 02:xx rows"
    assert _count(aut, "NYC", date(2026, 11, 2), 1) >= 8, "autumn needs NYC Nov 2 01:xx rows"

    summ = results["summer"]
    assert summ["ambiguous"] == 0 and summ["nonexistent"] == 0, "summer control must be clean"

    fy = results["full_year"]
    assert fy["nonexistent"] == 0
    assert _count(fy, "BER", date(2026, 3, 30), 2) >= 8
    assert _count(fy, "BER", date(2026, 10, 26), 1) >= 8
    assert _count(fy, "BER", date(2026, 10, 26), 2) >= 8
    assert _count(fy, "NYC", date(2026, 3, 9), 2) >= 8
    assert _count(fy, "NYC", date(2026, 11, 2), 1) >= 8
    print("all assertions pass")


if __name__ == "__main__":
    main()
