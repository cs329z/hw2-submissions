"""Read the four close exports into plain records."""

from __future__ import annotations

import bisect
import csv
import json
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path


@dataclass(frozen=True, slots=True)
class InvoiceLine:
    line_id: str
    invoice_id: str
    region: str
    sku: str
    quantity: int
    service_start: date
    service_end: date


@dataclass(slots=True)
class CatalogItem:
    sku: str
    product_line: str
    recognition: str
    prices: list[tuple[date, int]] = field(default_factory=list)  # (valid_from, standalone price), ascending
    dates: list[date] = field(default_factory=list)

    def price_on(self, day: date) -> int:
        """Standalone price for this SKU in effect on day."""
        idx = bisect.bisect_right(self.dates, day) - 1
        return self.prices[idx][1]


def read_catalog(data_dir: Path) -> dict[str, CatalogItem]:
    catalog: dict[str, CatalogItem] = {}
    with (data_dir / "catalog.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            item = catalog.setdefault(row["sku"], CatalogItem(row["sku"], row["product_line"], row["recognition"]))
            item.prices.append((date.fromisoformat(row["valid_from"]), int(row["standalone_price_usd_cents"])))
    for item in catalog.values():
        item.prices.sort()
        item.dates = [p[0] for p in item.prices]
    return catalog


def read_invoices(data_dir: Path) -> dict[str, list[InvoiceLine]]:
    invoices: dict[str, list[InvoiceLine]] = {}
    with (data_dir / "invoices.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            line = InvoiceLine(
                row["line_id"],
                row["invoice_id"],
                row["region"],
                row["sku"],
                int(row["quantity"]),
                date.fromisoformat(row["service_start"]),
                date.fromisoformat(row["service_end"]),
            )
            invoices.setdefault(line.invoice_id, []).append(line)
    for lines in invoices.values():
        lines.sort(key=lambda line: line.line_id)
    return invoices


def read_rates(data_dir: Path) -> dict[tuple[date, str], Decimal]:
    with (data_dir / "fx_rates.csv").open(newline="") as f:
        return {(date.fromisoformat(row["date"]), row["currency"]): Decimal(row["usd_per_unit"]) for row in csv.DictReader(f)}


def read_events(data_dir: Path) -> list[dict]:
    with (data_dir / "events.jsonl").open() as f:
        return [json.loads(line) for line in f if line.strip()]
