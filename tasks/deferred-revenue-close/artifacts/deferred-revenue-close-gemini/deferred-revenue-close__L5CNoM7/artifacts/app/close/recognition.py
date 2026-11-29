"""Revenue schedules per invoice line and charge, cancellations on refund, and the close rollforward."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from close.loaders import CatalogItem, InvoiceLine
from close.money import allocate, to_usd_cents
from close.webhooks import Transaction


@dataclass(slots=True)
class Piece:
    start_day: date
    end_day: date
    cents: int


@dataclass(slots=True)
class ActiveLine:
    line_id: str
    invoice_id: str
    region: str
    sku: str
    quantity: int
    service_start: date
    service_end: date
    current_service_end: date
    active_pieces: list[Piece] = field(default_factory=list)


@dataclass
class CloseResult:
    month: str
    revenue: dict[tuple[str, str], int]  # (product_line, region) -> recognized_cents
    deferred: dict[str, dict[str, int]]  # product_line -> {opening, billings, recognized, refunds, credits, closing}


def piece_cumsum(p: Piece, day: date) -> int:
    """Cumulative cents in piece from start_day up to `day` inclusive."""
    n = (p.end_day - p.start_day).days + 1
    if n <= 0 or p.cents == 0:
        return 0
    k = (day - p.start_day).days
    if k < 0:
        return 0
    if k >= n:
        return p.cents
    q, r = divmod(p.cents, n)
    if k < r:
        return (k + 1) * (q + 1)
    return r + (k + 1) * q


def piece_cents_after(p: Piece, d: date) -> int:
    """Number of cents in piece falling strictly after date d (i.e. on days > d)."""
    if d >= p.end_day:
        return 0
    if d < p.start_day:
        return p.cents
    return p.cents - piece_cumsum(p, d)


def piece_range_cents(p: Piece, d_cap: date | None, r_start: date, r_end: date) -> int:
    """Cents in piece falling in [r_start, r_end], capped at d_cap."""
    if d_cap is not None:
        r_end = min(r_end, d_cap)
    if r_start > r_end:
        return 0
    return piece_cumsum(p, r_end) - piece_cumsum(p, r_start - timedelta(days=1))


def build_entries(
    txns: list[Transaction],
    invoices: dict[str, list[InvoiceLine]],
    catalog: dict[str, CatalogItem],
    rates: dict[tuple[str, str], Decimal],
    month: str,
) -> CloseResult:
    """Simulate revenue recognition and deferred rollforward up to month M."""
    year, month_num = map(int, month.split("-"))
    m_start = date(year, month_num, 1)
    if month_num == 12:
        next_m_start = date(year + 1, 1, 1)
    else:
        next_m_start = date(year, month_num + 1, 1)
    m_end = next_m_start - timedelta(days=1)

    # Wrap invoice lines
    active_lines_by_inv: dict[str, list[ActiveLine]] = {}
    active_lines_by_id: dict[str, ActiveLine] = {}
    for inv_id, lines in invoices.items():
        inv_active = [
            ActiveLine(
                l.line_id,
                l.invoice_id,
                l.region,
                l.sku,
                l.quantity,
                l.service_start,
                l.service_end,
                l.service_end,
            )
            for l in lines
        ]
        active_lines_by_inv[inv_id] = inv_active
        for al in inv_active:
            active_lines_by_id[al.line_id] = al

    # Rollforward buckets
    recognized_revenue: dict[tuple[str, str], int] = defaultdict(int)
    billings_in_m: dict[str, int] = defaultdict(int)
    refunds_in_m: dict[str, int] = defaultdict(int)
    credits_in_m: dict[str, int] = defaultdict(int)
    recognized_in_m: dict[str, int] = defaultdict(int)

    billings_before: dict[str, int] = defaultdict(int)
    refunds_before: dict[str, int] = defaultdict(int)
    credits_before: dict[str, int] = defaultdict(int)
    recognized_before: dict[str, int] = defaultdict(int)

    def record_transaction(kind: str, day: date, pl: str, reg: str, cents: int) -> None:
        if day < m_start:
            if kind == "billing":
                billings_before[pl] += cents
            elif kind == "refund":
                refunds_before[pl] += cents
            elif kind == "credit":
                credits_before[pl] += cents
            elif kind == "recognized":
                recognized_before[pl] += cents
        elif day <= m_end:
            if kind == "billing":
                billings_in_m[pl] += cents
            elif kind == "refund":
                refunds_in_m[pl] += cents
            elif kind == "credit":
                credits_in_m[pl] += cents
            elif kind == "recognized":
                recognized_in_m[pl] += cents
                recognized_revenue[(pl, reg)] += cents

    def finalize_piece(p: Piece, d_cap: date | None, pl: str, reg: str) -> None:
        c_before = piece_range_cents(p, d_cap, p.start_day, m_start - timedelta(days=1))
        if c_before:
            recognized_before[pl] += c_before
        c_in_m = piece_range_cents(p, d_cap, m_start, m_end)
        if c_in_m:
            recognized_in_m[pl] += c_in_m
            recognized_revenue[(pl, reg)] += c_in_m

    def clear_and_cap_pieces(line: ActiveLine, d: date) -> int:
        sku_item = catalog[line.sku]
        pl = sku_item.product_line
        reg = line.region
        total_remaining = 0
        for p in line.active_pieces:
            rem = piece_cents_after(p, d)
            total_remaining += rem
            finalize_piece(p, d, pl, reg)
        line.active_pieces = []
        return total_remaining

    for txn in txns:
        d = txn.day
        if d > m_end:
            continue

        rate = rates[(d.isoformat(), txn.currency)] if txn.currency else Decimal(1)

        if txn.kind == "charge":
            inv_lines = active_lines_by_inv[txn.invoice_id]
            total_cents = to_usd_cents(txn.amount_minor, txn.currency, rate)
            weights = [(l.line_id, catalog[l.sku].price_on(d) * l.quantity) for l in inv_lines]
            shares = allocate(total_cents, weights)
            for line in inv_lines:
                share = shares[line.line_id]
                sku_item = catalog[line.sku]
                pl = sku_item.product_line
                reg = line.region
                record_transaction("billing", d, pl, reg, share)

                if sku_item.recognition == "point_in_time":
                    if line.service_start <= d:
                        record_transaction("recognized", d, pl, reg, share)
                    else:
                        line.active_pieces.append(Piece(line.service_start, line.service_start, share))
                else:
                    s_start = line.service_start
                    s_end = line.current_service_end
                    p = Piece(s_start, s_end, share)
                    if d < s_start:
                        line.active_pieces.append(p)
                    else:
                        rem = piece_cents_after(p, d)
                        catchup = share - rem
                        if catchup:
                            record_transaction("recognized", d, pl, reg, catchup)
                        if rem > 0:
                            line.active_pieces.append(Piece(d + timedelta(days=1), s_end, rem))

        elif txn.kind == "refund":
            inv_lines = active_lines_by_inv[txn.invoice_id]
            total_cents = to_usd_cents(txn.amount_minor, txn.currency, rate)
            weights = [(l.line_id, catalog[l.sku].price_on(d) * l.quantity) for l in inv_lines]
            shares = allocate(total_cents, weights)
            for line in inv_lines:
                line_refund = shares[line.line_id]
                sku_item = catalog[line.sku]
                pl = sku_item.product_line
                reg = line.region
                remaining = clear_and_cap_pieces(line, d)
                record_transaction("refund", d, pl, reg, line_refund)
                record_transaction("recognized", d, pl, reg, remaining - line_refund)

        elif txn.kind == "credit_note":
            line = active_lines_by_id[txn.line_id]
            sku_item = catalog[line.sku]
            pl = sku_item.product_line
            reg = line.region
            C = to_usd_cents(txn.amount_minor, txn.currency, rate)
            record_transaction("credit", d, pl, reg, C)
            remaining = clear_and_cap_pieces(line, d)
            R = min(C, remaining)
            K = remaining - R
            if sku_item.recognition == "point_in_time":
                if line.service_start > d and K > 0:
                    line.active_pieces.append(Piece(line.service_start, line.service_start, K))
            else:
                start_after = max(d + timedelta(days=1), line.service_start)
                if start_after <= line.current_service_end and K > 0:
                    line.active_pieces.append(Piece(start_after, line.current_service_end, K))
            if C > R:
                record_transaction("recognized", d, pl, reg, -(C - R))

        elif txn.kind == "service_extended":
            line = active_lines_by_id[txn.line_id]
            line.current_service_end = txn.new_service_end
            remaining = clear_and_cap_pieces(line, d)
            start_after = max(d + timedelta(days=1), line.service_start)
            if start_after <= txn.new_service_end and remaining > 0:
                line.active_pieces.append(Piece(start_after, txn.new_service_end, remaining))

    # Finalize remaining active pieces
    for line in active_lines_by_id.values():
        sku_item = catalog[line.sku]
        pl = sku_item.product_line
        reg = line.region
        for p in line.active_pieces:
            finalize_piece(p, None, pl, reg)

    # Deferred rollforward
    deferred: dict[str, dict[str, int]] = {}
    for pl in ("core", "addon", "services"):
        opening = billings_before[pl] - recognized_before[pl] - refunds_before[pl] - credits_before[pl]
        b = billings_in_m[pl]
        rec = recognized_in_m[pl]
        ref = refunds_in_m[pl]
        cred = credits_in_m[pl]
        closing = opening + b - rec - ref - cred
        deferred[pl] = {
            "opening": opening,
            "billings": b,
            "recognized": rec,
            "refunds": ref,
            "credits": cred,
            "closing": closing,
        }

    return CloseResult(month=month, revenue=recognized_revenue, deferred=deferred)
