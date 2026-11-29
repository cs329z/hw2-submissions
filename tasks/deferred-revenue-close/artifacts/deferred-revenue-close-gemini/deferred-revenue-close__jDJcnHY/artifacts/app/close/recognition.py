"""Revenue recognition engine and deferred revenue rollforward calculation."""

from __future__ import annotations

import calendar
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from close.loaders import CatalogItem, InvoiceLine
from close.money import allocate, to_usd_cents
from close.webhooks import Transaction

PRODUCT_LINES = ("core", "addon", "services")
REGIONS = ("NA", "EU", "JP", "ME")


def segment_cents_through(start: date, end: date, total: int, d: date) -> int:
    """Cumulative cents recognized from start through d inclusive."""
    if d < start:
        return 0
    if d >= end:
        return total
    n = (end - start).days + 1
    q, r = divmod(total, n)
    k = (d - start).days + 1
    if k <= r:
        return k * (q + 1)
    else:
        return r * (q + 1) + (k - r) * q


def calculate_close(
    txns: list[Transaction],
    invoices: dict[str, list[InvoiceLine]],
    lines_by_id: dict[str, InvoiceLine],
    catalog: dict[str, CatalogItem],
    rates: dict[tuple[date, str], Decimal],
    month: str,
) -> tuple[dict[tuple[str, str], int], dict[str, tuple[int, int, int, int, int, int]]]:
    """Calculate recognized revenue by (product_line, region) and deferred rollforward by product_line."""
    y, m = map(int, month.split("-"))
    m_start = date(y, m, 1)
    m_end = date(y, m, calendar.monthrange(y, m)[1])

    rev_before: dict[str, int] = defaultdict(int)
    rev_in_m: dict[str, int] = defaultdict(int)
    rev_by_reg: dict[tuple[str, str], int] = defaultdict(int)

    billings_before: dict[str, int] = defaultdict(int)
    billings_in_m: dict[str, int] = defaultdict(int)
    refunds_before: dict[str, int] = defaultdict(int)
    refunds_in_m: dict[str, int] = defaultdict(int)
    credits_before: dict[str, int] = defaultdict(int)
    credits_in_m: dict[str, int] = defaultdict(int)

    def record_point_event(kind: str, d: date, pl: str, reg: str, cents: int) -> None:
        if d < m_start:
            if kind == "billing":
                billings_before[pl] += cents
            elif kind == "refund":
                refunds_before[pl] += cents
            elif kind == "credit":
                credits_before[pl] += cents
            elif kind == "recognized":
                rev_before[pl] += cents
        elif d <= m_end:
            if kind == "billing":
                billings_in_m[pl] += cents
            elif kind == "refund":
                refunds_in_m[pl] += cents
            elif kind == "credit":
                credits_in_m[pl] += cents
            elif kind == "recognized":
                rev_in_m[pl] += cents
                rev_by_reg[(pl, reg)] += cents

    def record_segment_range(
        eff_start: date, eff_end: date, orig_start: date, orig_end: date, orig_cents: int, pl: str, reg: str
    ) -> None:
        to_before = min(eff_end, m_start - timedelta(days=1))
        if eff_start <= to_before:
            cents = segment_cents_through(orig_start, orig_end, orig_cents, to_before) - segment_cents_through(
                orig_start, orig_end, orig_cents, eff_start - timedelta(days=1)
            )
            rev_before[pl] += cents

        from_m = max(eff_start, m_start)
        to_m = min(eff_end, m_end)
        if from_m <= to_m:
            cents = segment_cents_through(orig_start, orig_end, orig_cents, to_m) - segment_cents_through(
                orig_start, orig_end, orig_cents, from_m - timedelta(days=1)
            )
            rev_in_m[pl] += cents
            rev_by_reg[(pl, reg)] += cents

    service_end_map: dict[str, date] = {lid: line.service_end for lid, line in lines_by_id.items()}
    line_segments: dict[str, list[list]] = defaultdict(list)

    for txn in txns:
        if txn.day > m_end:
            continue

        etype = txn.kind
        d = txn.day
        curr = txn.currency

        if etype == "charge.succeeded":
            amt = to_usd_cents(txn.amount_minor, curr, rates[(d, curr)])
            lines = invoices[txn.invoice_id]
            weights = [(l.line_id, catalog[l.sku].price_on(d) * l.quantity) for l in lines]
            shares = allocate(amt, weights)
            for l in lines:
                lid = l.line_id
                item = catalog[l.sku]
                pl = item.product_line
                reg = l.region
                sh = shares[lid]
                record_point_event("billing", d, pl, reg, sh)

                rec = item.recognition
                s_end = service_end_map[lid]
                s_start = l.service_start

                if rec == "point_in_time":
                    if s_start <= d:
                        record_point_event("recognized", d, pl, reg, sh)
                    else:
                        line_segments[lid].append([s_start, s_start, sh])
                else:
                    if d < s_start:
                        line_segments[lid].append([s_start, s_end, sh])
                    else:
                        catch_up = segment_cents_through(s_start, s_end, sh, d)
                        if catch_up > 0:
                            record_point_event("recognized", d, pl, reg, catch_up)
                        rem = sh - catch_up
                        if rem > 0 and d + timedelta(days=1) <= s_end:
                            line_segments[lid].append([d + timedelta(days=1), s_end, rem])

        elif etype in ("refund.succeeded", "dispute.lost"):
            amt = to_usd_cents(txn.amount_minor, curr, rates[(d, curr)])
            lines = invoices[txn.invoice_id]
            weights = [(l.line_id, catalog[l.sku].price_on(d) * l.quantity) for l in lines]
            shares = allocate(amt, weights)
            for l in lines:
                lid = l.line_id
                item = catalog[l.sku]
                pl = item.product_line
                reg = l.region
                line_ref = shares[lid]
                record_point_event("refund", d, pl, reg, line_ref)

                rem = 0
                for seg in line_segments[lid]:
                    through_d = segment_cents_through(seg[0], seg[1], seg[2], d)
                    if through_d > 0:
                        record_segment_range(seg[0], min(seg[1], d), seg[0], seg[1], seg[2], pl, reg)
                    rem += seg[2] - through_d
                line_segments[lid].clear()

                breakage = rem - line_ref
                record_point_event("recognized", d, pl, reg, breakage)

        elif etype == "credit_note.issued":
            assert txn.line_id is not None
            lid = txn.line_id
            l = lines_by_id[lid]
            item = catalog[l.sku]
            pl = item.product_line
            reg = l.region
            amt = to_usd_cents(txn.amount_minor, curr, rates[(d, curr)])
            record_point_event("credit", d, pl, reg, amt)

            rem = 0
            for seg in line_segments[lid]:
                through_d = segment_cents_through(seg[0], seg[1], seg[2], d)
                if through_d > 0:
                    record_segment_range(seg[0], min(seg[1], d), seg[0], seg[1], seg[2], pl, reg)
                rem += seg[2] - through_d
            line_segments[lid].clear()

            red = min(amt, rem)
            k = rem - red
            if amt > red:
                record_point_event("recognized", d, pl, reg, -(amt - red))

            rec = item.recognition
            if rec == "point_in_time":
                if l.service_start > d and k > 0:
                    line_segments[lid].append([l.service_start, l.service_start, k])
            else:
                s_start = max(d + timedelta(days=1), l.service_start)
                s_end = service_end_map[lid]
                if s_end >= s_start and k > 0:
                    line_segments[lid].append([s_start, s_end, k])

        elif etype == "service.extended":
            assert txn.line_id is not None
            assert txn.new_service_end is not None
            lid = txn.line_id
            l = lines_by_id[lid]
            item = catalog[l.sku]
            pl = item.product_line
            reg = l.region
            new_end = txn.new_service_end
            service_end_map[lid] = new_end

            rem = 0
            for seg in line_segments[lid]:
                through_d = segment_cents_through(seg[0], seg[1], seg[2], d)
                if through_d > 0:
                    record_segment_range(seg[0], min(seg[1], d), seg[0], seg[1], seg[2], pl, reg)
                rem += seg[2] - through_d
            line_segments[lid].clear()

            s_start = max(d + timedelta(days=1), l.service_start)
            if new_end >= s_start and rem > 0:
                line_segments[lid].append([s_start, new_end, rem])

    # Record active segments that were in force at month end
    for lid, segs in line_segments.items():
        l = lines_by_id[lid]
        item = catalog[l.sku]
        pl = item.product_line
        reg = l.region
        for s_start, s_end, s_cents in segs:
            record_segment_range(s_start, s_end, s_start, s_end, s_cents, pl, reg)

    revenue: dict[tuple[str, str], int] = {}
    for pl in PRODUCT_LINES:
        for reg in REGIONS:
            revenue[(pl, reg)] = rev_by_reg[(pl, reg)]

    deferred: dict[str, tuple[int, int, int, int, int, int]] = {}
    for pl in PRODUCT_LINES:
        op = billings_before[pl] - rev_before[pl] - refunds_before[pl] - credits_before[pl]
        b = billings_in_m[pl]
        r = rev_in_m[pl]
        ref = refunds_in_m[pl]
        c = credits_in_m[pl]
        cl = op + b - r - ref - c
        deferred[pl] = (op, b, r, ref, c, cl)

    return revenue, deferred
