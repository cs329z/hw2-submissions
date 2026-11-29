"""Revenue schedules per invoice line and charge (in closed form), cancellations on refund, and ledger entries."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field, replace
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


@dataclass
class Schedule:
    """`sign` × (`per_day` cents on each day start..end, plus one more cent on each day start..bonus_until)."""
    product_line: str
    region: str
    start: date
    end: date
    per_day: int
    bonus_until: date
    sign: int = 1  # -1 for the reduction made by a credit note
    visible_from: date | None = None  # days before it were recognised at once as a catch-up

    def cents_between(self, first: date, last: date) -> int:
        """Cents scheduled on days first..last inclusive (0 when the ranges do not overlap)."""
        lo, hi = max(first, self.start, self.visible_from or self.start), min(last, self.end)
        if lo > hi:
            return 0
        bonus_days = max(0, (min(hi, self.bonus_until) - lo).days + 1)
        return self.sign * (self.per_day * ((hi - lo).days + 1) + bonus_days)


@dataclass
class Ledger:
    entries: list[Entry] = field(default_factory=list)
    schedules: list[Schedule] = field(default_factory=list)


def spread(total: int, product_line: str, region: str, start: date, end: date, sign: int = 1) -> Schedule:
    """Spread `total` cents evenly over start..end inclusive; earlier days take the leftover cents."""
    days = (end - start).days + 1
    per_day, leftover = divmod(total, days)
    return Schedule(product_line, region, start, end, per_day, start + timedelta(days=leftover - 1), sign)


def build_entries(txns: list[Transaction], invoices: dict[str, list[InvoiceLine]], catalog: dict[str, CatalogItem],
                  rates: dict[tuple[str, str], Decimal]) -> Ledger:
    """Transaction entries plus every line's remaining revenue schedules."""
    ledger = Ledger()
    by_line: dict[str, list[Schedule]] = defaultdict(list)
    for txn in txns:
        lines = invoices[txn.invoice_id]
        rate = rates[(txn.day.isoformat(), txn.currency)]
        cents = to_usd_cents(txn.amount_minor, txn.currency, rate)
        if txn.kind == "extension":
            index, line = next((i, line) for i, line in enumerate(lines) if line.line_id == txn.line_id)
            moved = 0
            for schedule in by_line[line.line_id]:
                moved += schedule.cents_between(txn.day + timedelta(days=1), schedule.end)
                schedule.end = min(schedule.end, txn.day)
            lines[index] = replace(line, service_end=txn.new_service_end)
            if moved:
                item = catalog[line.sku]
                first = max(txn.day + timedelta(days=1), line.service_start)
                by_line[line.line_id].append(spread(moved, item.product_line, line.region, first, txn.new_service_end))
            continue
        if txn.kind == "credit":
            line = next(line for line in lines if line.line_id == txn.line_id)
            item = catalog[line.sku]
            remaining = 0
            for schedule in by_line[line.line_id]:
                remaining += schedule.cents_between(txn.day + timedelta(days=1), schedule.end)
                schedule.end = min(schedule.end, txn.day)
            reduction = min(cents, remaining)
            if remaining - reduction:
                first = max(txn.day + timedelta(days=1), line.service_start)
                last = line.service_end if item.recognition == "ratable" else line.service_start
                by_line[line.line_id].append(spread(remaining - reduction, item.product_line, line.region, first, last))
            ledger.entries.append(Entry("credit", txn.day, item.product_line, line.region, cents, txn.occurred_at))
            ledger.entries.append(Entry("recognized", txn.day, item.product_line, line.region, -(cents - reduction),
                                        txn.occurred_at))
            continue
        weights = [(line.line_id, catalog[line.sku].price_on(txn.day) * line.quantity) for line in lines]
        shares = allocate(cents, weights)
        for line in lines:
            item = catalog[line.sku]
            share = shares[line.line_id]
            if txn.kind == "charge":
                ledger.entries.append(Entry("billing", txn.day, item.product_line, line.region, share, txn.occurred_at))
                end = line.service_end if item.recognition == "ratable" else line.service_start
                schedule = spread(share, item.product_line, line.region, line.service_start, end)
                caught_up = schedule.cents_between(schedule.start, txn.day)
                if caught_up:
                    ledger.entries.append(Entry("recognized", txn.day, item.product_line, line.region, caught_up,
                                                txn.occurred_at))
                    schedule.visible_from = txn.day + timedelta(days=1)
                by_line[line.line_id].append(schedule)
                continue
            remaining = 0
            for schedule in by_line[line.line_id]:
                remaining += schedule.cents_between(txn.day + timedelta(days=1), schedule.end)
                schedule.end = min(schedule.end, txn.day)
            ledger.entries.append(Entry("refund", txn.day, item.product_line, line.region, share, txn.occurred_at))
            ledger.entries.append(Entry("recognized", txn.day, item.product_line, line.region, remaining - share,
                                        txn.occurred_at))
    ledger.schedules = [schedule for schedules in by_line.values() for schedule in schedules]
    return ledger
