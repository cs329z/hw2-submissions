"""Aggregate ledger entries into the two close files for one month."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from close.recognition import Entry

PRODUCT_LINES = ("core", "addon", "services")
REGIONS = ("NA", "EU", "JP", "ME")


def month_key(entry: Entry) -> str:
    """Accounting period (YYYY-MM) an entry belongs to."""
    return (entry.posted_at or entry.day.isoformat())[:7]


def write_close(entries: list[Entry], month: str, out_dir: Path) -> None:
    """Write revenue_<month>.csv and deferred_<month>.csv into `out_dir`."""
    revenue: dict[tuple[str, str], int] = defaultdict(int)
    in_month: dict[tuple[str, str], int] = defaultdict(int)
    before: dict[str, int] = defaultdict(int)
    sign = {"billing": 1, "recognized": -1, "refund": -1, "credit": -1}
    for entry in entries:
        key = month_key(entry)
        if key == month:
            in_month[(entry.product_line, entry.kind)] += entry.cents
            if entry.kind == "recognized":
                revenue[(entry.product_line, entry.region)] += entry.cents
        elif key < month:
            before[entry.product_line] += sign[entry.kind] * entry.cents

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
