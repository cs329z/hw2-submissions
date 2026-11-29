"""Aggregate the ledger into the two close files for one month."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

from close.recognition import Entry, Ledger

PRODUCT_LINES = ("core", "addon", "services")
REGIONS = ("NA", "EU", "JP", "ME")


def month_key(entry: Entry) -> str:
    """Accounting period (YYYY-MM) an entry belongs to."""
    return entry.day.strftime("%Y-%m")


def month_bounds(month: str) -> tuple[date, date]:
    year, number = int(month[:4]), int(month[5:])
    first = date(year, number, 1)
    return first, date(year + number // 12, number % 12 + 1, 1) - timedelta(days=1)


def write_close(ledger: Ledger, month: str, out_dir: Path) -> None:
    """Write revenue_<month>.csv and deferred_<month>.csv into `out_dir`."""
    revenue: dict[tuple[str, str], int] = defaultdict(int)
    in_month: dict[tuple[str, str], int] = defaultdict(int)
    before: dict[str, int] = defaultdict(int)
    sign = {"billing": 1, "recognized": -1, "refund": -1, "credit": -1}
    for entry in ledger.entries:
        key = month_key(entry)
        if key == month:
            in_month[(entry.product_line, entry.kind)] += entry.cents
            if entry.kind == "recognized":
                revenue[(entry.product_line, entry.region)] += entry.cents
        elif key < month:
            before[entry.product_line] += sign[entry.kind] * entry.cents
    first, last = month_bounds(month)
    for schedule in ledger.schedules:
        cents = schedule.cents_between(first, last)
        in_month[(schedule.product_line, "recognized")] += cents
        revenue[(schedule.product_line, schedule.region)] += cents
        before[schedule.product_line] -= schedule.cents_between(schedule.start, first - timedelta(days=1))

    out_dir.mkdir(parents=True, exist_ok=True)
    rows = ["product_line,region,recognized_usd_cents"]
    rows += [f"{pl},{region},{revenue[(pl, region)]}" for pl in PRODUCT_LINES for region in REGIONS]
    (out_dir / f"revenue_{month}.csv").write_text("\n".join(rows) + "\n")

    rows = ["product_line,opening_usd_cents,billings_usd_cents,recognized_usd_cents,refunds_usd_cents,credits_usd_cents,"
            "closing_usd_cents"]
    for pl in PRODUCT_LINES:
        opening = before[pl]
        billings, recognized, refunds, credits = (in_month[(pl, k)] for k in ("billing", "recognized", "refund", "credit"))
        closing = opening + billings - recognized - refunds - credits
        rows.append(f"{pl},{opening},{billings},{recognized},{refunds},{credits},{closing}")
    (out_dir / f"deferred_{month}.csv").write_text("\n".join(rows) + "\n")
