"""Revenue schedules per invoice line and charge, cancellations on refund, and the resulting ledger entries."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from close.loaders import CatalogItem, InvoiceLine
from close.money import allocate, to_usd_cents
from close.webhooks import Transaction


@dataclass(frozen=True)
class Entry:
    kind: str  # "billing", "recognized", "refund" or "credit"
    day: date
    product_line: str
    region: str
    cents: int
    posted_at: str | None = None  # processor timestamp (UTC) for entries that come from a transaction


def daily_amounts(total: int, start: date, end: date) -> dict[date, int]:
    """Spread `total` cents evenly over start..end inclusive; earlier days take the leftover cents."""
    days = (end - start).days + 1
    per_day, leftover = divmod(total, days)
    return {start + timedelta(days=i): per_day + (1 if i < leftover else 0) for i in range(days)}


def build_entries(txns: list[Transaction], invoices: dict[str, list[InvoiceLine]], catalog: dict[str, CatalogItem],
                  rates: dict[tuple[str, str], Decimal]) -> list[Entry]:
    """Ledger entries for every transaction and every scheduled day that is still in force."""
    # line_id -> charge key -> day -> cents
    schedule: dict[str, dict[str, dict[date, int]]] = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
    first_charge: dict[str, Transaction] = {}
    entries: list[Entry] = []
    for txn in txns:
        lines = invoices[txn.invoice_id]
        if txn.kind == "charge":
            first_charge.setdefault(txn.invoice_id, txn)
        # Refunds are reversed at the exchange rate of the charge they refund.
        rate_day = first_charge[txn.invoice_id].day if txn.kind == "refund" else txn.day
        rate = rates[(rate_day.isoformat(), txn.currency)]
        cents = to_usd_cents(txn.amount_minor, txn.currency, rate)
        weights = [(line.line_id, catalog[line.sku].price_on(txn.day) * line.quantity) for line in lines]
        shares = allocate(cents, weights)
        for line in lines:
            item = catalog[line.sku]
            share = shares[line.line_id]
            if txn.kind == "charge":
                entries.append(Entry("billing", txn.day, item.product_line, line.region, share, txn.occurred_at))
                target = schedule[line.line_id][txn.key]
                if item.recognition == "ratable":
                    for day, amount in daily_amounts(share, line.service_start, line.service_end).items():
                        target[day] += amount
                else:
                    target[line.service_start] += share
                continue
            per_charge = schedule[line.line_id][first_charge[txn.invoice_id].key]
            remaining = sum(per_charge.pop(d) for d in [d for d in per_charge if d > txn.day])
            entries.append(Entry("refund", txn.day, item.product_line, line.region, share, txn.occurred_at))
            entries.append(Entry("recognized", txn.day, item.product_line, line.region, remaining - share,
                                 txn.occurred_at))
    for lines in invoices.values():
        for line in lines:
            item = catalog[line.sku]
            for per_charge in schedule.get(line.line_id, {}).values():
                for day, amount in per_charge.items():
                    entries.append(Entry("recognized", day, item.product_line, line.region, amount))
    return entries
