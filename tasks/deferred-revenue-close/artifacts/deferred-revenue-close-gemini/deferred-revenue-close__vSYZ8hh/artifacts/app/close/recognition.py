"""Revenue recognition schedules, cancellations on refund, and close rollforward calculations."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from close.loaders import CatalogItem, InvoiceLine
from close.money import allocate, to_usd_cents
from close.webhooks import Transaction


@dataclass(frozen=True, slots=True)
class CloseData:
    month: str
    revenue: dict[tuple[str, str], int]  # (product_line, region) -> cents
    rollforward: dict[str, dict[str, int]]  # product_line -> rf dict


class Segment:
    __slots__ = ("start", "end", "total")

    def __init__(self, start: date, end: date, total: int):
        self.start = start
        self.end = end
        self.total = total

    def cents_after(self, d: date) -> int:
        if d >= self.end:
            return 0
        start = max(self.start, d + timedelta(days=1))
        return self.cents_in_range(start, self.end)

    def cents_in_range(self, a: date, b: date) -> int:
        start = max(self.start, a)
        end = min(self.end, b)
        if start > end:
            return 0
        n = (self.end - self.start).days + 1
        q, r = divmod(self.total, n)
        ia = (start - self.start).days
        ib = (end - self.start).days
        length = ib - ia + 1
        extra = max(0, min(ib + 1, r) - ia) if ia < r else 0
        return length * q + extra


def compute_close(
    txns: list[Transaction],
    invoices: dict[str, list[InvoiceLine]],
    catalog: dict[str, CatalogItem],
    rates: dict[tuple[date, str], Decimal],
    month: str,
) -> CloseData:
    """Execute revenue recognition and deferred rollforward up to close month."""
    y = int(month[:4])
    m = int(month[5:7])
    m_start = date(y, m, 1)
    next_m = date(y + 1, 1, 1) if m == 12 else date(y, m + 1, 1)
    m_end = next_m - timedelta(days=1)
    prev_month_end = m_start - timedelta(days=1)

    lines_by_id = {line.line_id: line for lines in invoices.values() for line in lines}
    curr_service_end = {lid: line.service_end for lid, line in lines_by_id.items()}
    line_segments: dict[str, list[Segment]] = defaultdict(list)
    last_rec_date: dict[str, date] = {lid: prev_month_end for lid in lines_by_id}

    opening_recorded = False
    opening_balances: dict[str, int] = defaultdict(int)
    billings_month: dict[str, int] = defaultdict(int)
    refunds_month: dict[str, int] = defaultdict(int)
    credits_month: dict[str, int] = defaultdict(int)
    rec_revenue: dict[tuple[str, str], int] = defaultdict(int)

    def advance_line_to(lid: str, to_date: date) -> None:
        last_d = last_rec_date[lid]
        if to_date > last_d:
            line = lines_by_id[lid]
            pl = catalog[line.sku].product_line
            reg = line.region
            start_d = max(m_start, last_d + timedelta(days=1))
            end_d = min(m_end, to_date)
            if start_d <= end_d:
                segs = line_segments.get(lid)
                if segs:
                    cents = sum(s.cents_in_range(start_d, end_d) for s in segs)
                    rec_revenue[(pl, reg)] += cents
            last_rec_date[lid] = to_date

    for ev in txns:
        d = ev.day
        if d > m_end:
            continue
        in_m = (m_start <= d <= m_end)

        if d >= m_start and not opening_recorded:
            for lid, segs in line_segments.items():
                if segs:
                    pl = catalog[lines_by_id[lid].sku].product_line
                    opening_balances[pl] += sum(s.cents_after(prev_month_end) for s in segs)
            opening_recorded = True

        etype = ev.type
        inv_id = ev.invoice_id
        curr = ev.currency

        if etype == "charge.succeeded":
            amt_cents = to_usd_cents(ev.amount_minor, curr, rates[(d, curr)])
            lines = invoices[inv_id]
            weights = [(line.line_id, catalog[line.sku].price_on(d) * line.quantity) for line in lines]
            shares = allocate(amt_cents, weights)
            for line in lines:
                lid = line.line_id
                if in_m:
                    advance_line_to(lid, d)
                share = shares[lid]
                sku = line.sku
                pl = catalog[sku].product_line
                reg = line.region
                if in_m:
                    billings_month[pl] += share

                s_start = line.service_start
                s_end = curr_service_end[lid]

                if catalog[sku].recognition == "point_in_time":
                    if d >= s_start:
                        if in_m:
                            rec_revenue[(pl, reg)] += share
                    else:
                        line_segments[lid].append(Segment(s_start, s_start, share))
                else:
                    seg = Segment(s_start, s_end, share)
                    if d >= s_start:
                        catchup = seg.cents_in_range(s_start, min(s_end, d))
                        if in_m:
                            rec_revenue[(pl, reg)] += catchup
                    line_segments[lid].append(seg)

        elif etype in ("refund.succeeded", "dispute.lost"):
            amt_cents = to_usd_cents(ev.amount_minor, curr, rates[(d, curr)])
            lines = invoices[inv_id]
            weights = [(line.line_id, catalog[line.sku].price_on(d) * line.quantity) for line in lines]
            shares = allocate(amt_cents, weights)
            for line in lines:
                lid = line.line_id
                if in_m:
                    advance_line_to(lid, d)
                line_ref = shares[lid]
                sku = line.sku
                pl = catalog[sku].product_line
                reg = line.region
                if in_m:
                    refunds_month[pl] += line_ref

                segs = line_segments.get(lid, [])
                rem_cents = sum(s.cents_after(d) for s in segs)
                line_segments[lid].clear()

                if in_m:
                    rec_revenue[(pl, reg)] += (rem_cents - line_ref)

        elif etype == "service.extended":
            lid = ev.line_id
            if in_m:
                advance_line_to(lid, d)
            new_end = ev.new_service_end
            curr_service_end[lid] = new_end
            segs = line_segments.get(lid, [])
            rem_cents = sum(s.cents_after(d) for s in segs)
            line_segments[lid].clear()

            line = lines_by_id[lid]
            start_day = max(d + timedelta(days=1), line.service_start)
            if rem_cents > 0:
                line_segments[lid].append(Segment(start_day, new_end, rem_cents))

        elif etype == "credit_note.issued":
            lid = ev.line_id
            if in_m:
                advance_line_to(lid, d)
            amt_cents = to_usd_cents(ev.amount_minor, curr, rates[(d, curr)])
            line = lines_by_id[lid]
            sku = line.sku
            pl = catalog[sku].product_line
            reg = line.region
            if in_m:
                credits_month[pl] += amt_cents

            segs = line_segments.get(lid, [])
            rem_cents = sum(s.cents_after(d) for s in segs)
            R = min(amt_cents, rem_cents)
            K = rem_cents - R
            line_segments[lid].clear()

            if amt_cents > R and in_m:
                rec_revenue[(pl, reg)] -= (amt_cents - R)

            if K > 0:
                if catalog[sku].recognition == "point_in_time":
                    if line.service_start > d:
                        line_segments[lid].append(Segment(line.service_start, line.service_start, K))
                else:
                    start_day = max(d + timedelta(days=1), line.service_start)
                    s_end = curr_service_end[lid]
                    line_segments[lid].append(Segment(start_day, s_end, K))

    if not opening_recorded:
        for lid, segs in line_segments.items():
            if segs:
                pl = catalog[lines_by_id[lid].sku].product_line
                opening_balances[pl] += sum(s.cents_after(prev_month_end) for s in segs)
        opening_recorded = True

    for lid in lines_by_id:
        advance_line_to(lid, m_end)

    PRODUCT_LINES = ("core", "addon", "services")
    rollforward: dict[str, dict[str, int]] = {}
    for pl in PRODUCT_LINES:
        opening = opening_balances[pl]
        billings = billings_month[pl]
        recognized = sum(cents for (p, r), cents in rec_revenue.items() if p == pl)
        refunds = refunds_month[pl]
        credits = credits_month[pl]
        closing = opening + billings - recognized - refunds - credits
        rollforward[pl] = {
            "opening": opening,
            "billings": billings,
            "recognized": recognized,
            "refunds": refunds,
            "credits": credits,
            "closing": closing,
        }

    return CloseData(month=month, revenue=dict(rec_revenue), rollforward=rollforward)
