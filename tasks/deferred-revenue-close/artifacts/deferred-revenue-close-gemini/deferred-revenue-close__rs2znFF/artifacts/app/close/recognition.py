"""Revenue schedules per invoice line, adjustments, and monthly aggregation."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from close.loaders import CatalogItem, InvoiceLine
from close.money import allocate, to_usd_cents
from close.webhooks import Transaction


def sum_interval(T: int, start: date, end: date, range_start: date, range_end: date) -> int:
    """Sum cents of schedule(T, start, end) that fall within [range_start, range_end]."""
    N = (end - start).days + 1
    if N <= 0 or T == 0:
        return 0
    q, rem = divmod(T, N)
    s = max(start, range_start)
    e = min(end, range_end)
    if s > e:
        return 0
    i1 = (s - start).days
    i2 = (e - start).days
    count_high = max(0, min(i2 + 1, rem) - max(i1, 0))
    count_total = i2 - i1 + 1
    count_low = count_total - count_high
    return count_high * (q + 1) + count_low * q


def add_schedule_to_months(T: int, start: date, end: date, recognized_by_month: dict, key: tuple[str, str], range_start: date, range_end: date) -> None:
    """Distribute ratable cents in [range_start, range_end] into calendar months."""
    s = max(start, range_start)
    e = min(end, range_end)
    if s > e or T == 0:
        return
    cur = s
    while cur <= e:
        m_str = cur.isoformat()[:7]
        y, m = int(m_str[:4]), int(m_str[5:7])
        next_m = date(y + 1, 1, 1) if m == 12 else date(y, m + 1, 1)
        m_end = min(e, next_m - timedelta(days=1))
        amt = sum_interval(T, start, end, cur, m_end)
        if amt != 0:
            recognized_by_month[(m_str, key[0], key[1])] += amt
        cur = next_m


@dataclass
class CloseData:
    billings_month: dict[tuple[str, str], int]    # (month, product_line) -> cents
    refunds_month: dict[tuple[str, str], int]     # (month, product_line) -> cents
    credits_month: dict[tuple[str, str], int]     # (month, product_line) -> cents
    recognized_month: dict[tuple[str, str, str], int]  # (month, product_line, region) -> cents
    all_months: list[str]


def compute_close(
    txns: list[Transaction],
    invoices: dict[str, list[InvoiceLine]],
    catalog: dict[str, CatalogItem],
    rates: dict[tuple[date, str], Decimal],
) -> CloseData:
    """Process all transactions and build monthly accounting totals."""
    lines_by_id = {line.line_id: line for lines in invoices.values() for line in lines}
    line_end = {lid: line.service_end for lid, line in lines_by_id.items()}

    # line_id -> list of (T, start, end, valid_from)
    active_segments: dict[str, list[tuple[int, date, date, date]]] = defaultdict(list)

    billings_month: dict[tuple[str, str], int] = defaultdict(int)
    refunds_month: dict[tuple[str, str], int] = defaultdict(int)
    credits_month: dict[tuple[str, str], int] = defaultdict(int)
    recognized_month: dict[tuple[str, str, str], int] = defaultdict(int)

    for txn in txns:
        d = txn.day
        m_str = d.isoformat()[:7]
        rate = rates[(d, txn.currency)]

        if txn.type == "charge.succeeded":
            inv_lines = invoices[txn.invoice_id]
            usd_cents = to_usd_cents(txn.amount_minor, txn.currency, rate)
            weights = [(l.line_id, catalog[l.sku].price_on(d) * l.quantity) for l in inv_lines]
            shares = allocate(usd_cents, weights)
            for l in inv_lines:
                lid = l.line_id
                sh = shares[lid]
                item = catalog[l.sku]
                pl, rec = item.product_line, item.recognition
                reg = l.region
                billings_month[(m_str, pl)] += sh
                if rec == "point_in_time":
                    if d >= l.service_start:
                        recognized_month[(m_str, pl, reg)] += sh
                    else:
                        active_segments[lid].append((sh, l.service_start, l.service_start, l.service_start))
                else:  # ratable
                    st = l.service_start
                    en = line_end[lid]
                    catchup = sum_interval(sh, st, en, st, d)
                    if catchup > 0:
                        recognized_month[(m_str, pl, reg)] += catchup
                    if d < en:
                        active_segments[lid].append((sh, st, en, max(st, d + timedelta(days=1))))

        elif txn.type in ("refund.succeeded", "dispute.lost"):
            inv_lines = invoices[txn.invoice_id]
            usd_cents = to_usd_cents(txn.amount_minor, txn.currency, rate)
            weights = [(l.line_id, catalog[l.sku].price_on(d) * l.quantity) for l in inv_lines]
            shares = allocate(usd_cents, weights)
            for l in inv_lines:
                lid = l.line_id
                sh = shares[lid]
                item = catalog[l.sku]
                pl = item.product_line
                reg = l.region
                remaining = 0
                for T, st, en, vf in active_segments[lid]:
                    rem = sum_interval(T, st, en, d + timedelta(days=1), en)
                    remaining += rem
                    if vf <= d:
                        add_schedule_to_months(T, st, en, recognized_month, (pl, reg), vf, min(en, d))
                active_segments[lid].clear()
                refunds_month[(m_str, pl)] += sh
                recognized_month[(m_str, pl, reg)] += (remaining - sh)

        elif txn.type == "credit_note.issued":
            assert txn.line_id is not None
            lid = txn.line_id
            l = lines_by_id[lid]
            item = catalog[l.sku]
            pl, rec = item.product_line, item.recognition
            reg = l.region
            C = to_usd_cents(txn.amount_minor, txn.currency, rate)
            remaining = 0
            for T, st, en, vf in active_segments[lid]:
                rem = sum_interval(T, st, en, d + timedelta(days=1), en)
                remaining += rem
                if vf <= d:
                    add_schedule_to_months(T, st, en, recognized_month, (pl, reg), vf, min(en, d))
            active_segments[lid].clear()
            R = min(C, remaining)
            K = remaining - R
            if K > 0:
                if rec == "ratable":
                    st_new = max(d + timedelta(days=1), l.service_start)
                    en_new = line_end[lid]
                    active_segments[lid].append((K, st_new, en_new, st_new))
                else:
                    if l.service_start > d:
                        active_segments[lid].append((K, l.service_start, l.service_start, l.service_start))
            credits_month[(m_str, pl)] += C
            if C > R:
                recognized_month[(m_str, pl, reg)] -= (C - R)

        elif txn.type == "service.extended":
            assert txn.line_id is not None
            assert txn.new_service_end is not None
            lid = txn.line_id
            l = lines_by_id[lid]
            item = catalog[l.sku]
            pl = item.product_line
            reg = l.region
            new_end = txn.new_service_end
            remaining = 0
            for T, st, en, vf in active_segments[lid]:
                rem = sum_interval(T, st, en, d + timedelta(days=1), en)
                remaining += rem
                if vf <= d:
                    add_schedule_to_months(T, st, en, recognized_month, (pl, reg), vf, min(en, d))
            active_segments[lid].clear()
            line_end[lid] = new_end
            if remaining > 0:
                st_new = max(d + timedelta(days=1), l.service_start)
                active_segments[lid].append((remaining, st_new, new_end, st_new))

    # Flush all remaining active segments
    for lid, items in active_segments.items():
        l = lines_by_id[lid]
        item = catalog[l.sku]
        pl = item.product_line
        reg = l.region
        for T, st, en, vf in items:
            add_schedule_to_months(T, st, en, recognized_month, (pl, reg), vf, en)

    all_months = sorted(set([m for m, _ in billings_month] + [m for m, _, _ in recognized_month]))

    return CloseData(
        billings_month=billings_month,
        refunds_month=refunds_month,
        credits_month=credits_month,
        recognized_month=recognized_month,
        all_months=all_months,
    )
