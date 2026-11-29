"""Read the four close exports into plain records."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path


@dataclass(frozen=True)
class InvoiceLine:
    line_id: str
    invoice_id: str
    region: str
    sku: str
    quantity: int
    service_start: date
    service_end: date


@dataclass
class CatalogItem:
    sku: str
    product_line: str
    recognition: str
    prices: list[tuple[date, int]] = field(default_factory=list)  # (valid_from, standalone price), ascending

    def price_on(self, day: date) -> int:
        """Standalone price in effect on `day` (the latest valid_from on or before it)."""
        current = self.prices[0][1]
        for valid_from, price in self.prices:
            if valid_from <= day:
                current = price
        return current


def read_catalog(data_dir: Path) -> dict[str, CatalogItem]:
    catalog: dict[str, CatalogItem] = {}
    with (data_dir / "catalog.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            item = catalog.setdefault(row["sku"], CatalogItem(row["sku"], row["product_line"], row["recognition"]))
            item.prices.append((date.fromisoformat(row["valid_from"]), int(row["standalone_price_usd_cents"])))
    for item in catalog.values():
        item.prices.sort()
    return catalog


def read_invoices(data_dir: Path) -> dict[str, list[InvoiceLine]]:
    invoices: dict[str, list[InvoiceLine]] = {}
    with (data_dir / "invoices.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            line = InvoiceLine(row["line_id"], row["invoice_id"], row["region"], row["sku"], int(row["quantity"]),
                               date.fromisoformat(row["service_start"]), date.fromisoformat(row["service_end"]))
            invoices.setdefault(line.invoice_id, []).append(line)
    for lines in invoices.values():
        lines.sort(key=lambda line: line.line_id)
    return invoices


def read_rates(data_dir: Path) -> dict[tuple[str, str], Decimal]:
    with (data_dir / "fx_rates.csv").open(newline="") as f:
        return {(row["date"], row["currency"]): Decimal(row["usd_per_unit"]) for row in csv.DictReader(f)}


# The fields the close uses; every event line also carries the processor's own, much larger, event body.
EVENT_FIELDS = ("event_id", "idempotency_key", "type", "livemode", "occurred_at", "invoice_id", "currency", "amount_minor",
                "line_id", "new_service_end")


def read_events(data_dir: Path) -> list[dict]:
    events = []
    with (data_dir / "events.jsonl").open() as f:
        for line in f:
            if line.strip():
                event = json.loads(line)
                events.append({name: event[name] for name in EVENT_FIELDS if name in event})
    return events
