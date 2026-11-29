"""Revenue schedules per invoice line and charge, cancellations, extensions, and close calculations."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from close.loaders import CatalogItem, InvoiceLine
from close.money import allocate, to_usd_cents
from close.webhooks import Transaction

FAR_FUTURE = date(9999, 12, 31)


def sum_interval(total: int, start: date, end: date, q_start: date, q_end: date) -> int:
    """Sum of daily cents recognized over [q_start, q_end] intersect [start, end]."""
    days = (end - start).days + 1
    per_day, leftover = divmod(total, days)
    a = max(start, q_start)
    b = min(end, q_end)
    if a > b:
        return 0
    split_date = start + timedelta(days=leftover)
    p1_end = min(b, split_date - timedelta(days=1))
    p1_days = max(0, (p1_end - a).days + 1) if a <= p1_end else 0
    p2_start = max(a, split_date)
    p2_days = max(0, (b - p2_start).days + 1) if p2_start <= b else 0
    return p1_days * (per_day + 1) + p2_days * per_day


def remaining_after(pieces: list[tuple[int, date, date]], d: date) -> int:
    """Return total cents scheduled strictly after calendar date `d` across all pieces."""
    return sum(sum_interval(tot, s, e, d + timedelta(days=1), FAR_FUTURE) for tot, s, e in pieces)


def truncate_pieces_after(pieces: list[tuple[int, date, date]], d: date) -> list[tuple[int, date, date]]:
    """Truncate pieces so that any schedule after `d` is removed, keeping exact schedule on or before `d`."""
    new_pieces: list[tuple[int, date, date]] = []
    for tot, s, e in pieces:
        if e <= d:
            new_pieces.append((tot, s, e))
        elif s <= d:
            kept_tot = sum_interval(tot, s, e, s, d)
            if kept_tot > 0:
                new_pieces.append((kept_tot, s, d))
    return new_pieces


def month_range(m_str: str) -> tuple[date, date]:
    """Return (first_day, last_day) inclusive for YYYY-MM."""
    y, mo = map(int, m_str.split("-"))
    if mo == 12:
        return date(y, 12, 1), date(y, 12, 31)
    return date(y, mo, 1), date(y, mo + 1, 1) - timedelta(days=1)


@dataclass
class CloseResult:
    # (product_line, region) -> recognized US cents in close_month
    revenue: dict[tuple[str, str], int]
    # product_line -> (opening, billings, recognized, refunds, credits, closing)
    rollforward: dict[str, tuple[int, int, int, int, int, int]]


def run_close_pipeline(
    txns: list[Transaction],
    invoices: dict[str, list[InvoiceLine]],
    lines_by_id: dict[str, InvoiceLine],
    catalog: dict[str, CatalogItem],
    rates: dict[tuple[str, str], Decimal],
    close_month: str,
) -> CloseResult:
    """Process all transactions and return close results for `close_month`."""
    line_service_end: dict[str, date] = {lid: line.service_end for lid, line in lines_by_id.items()}
    line_pieces: dict[str, list[tuple[int, date, date]]] = defaultdict(list)
    line_pit: dict[str, list[tuple[int, date]]] = defaultdict(list)

    # Monthly rollforward accumulation:
    # monthly_roll[month][product_line] = {"billings": 0, "refunds": 0, "credits": 0, "recognized_event": 0, "recognized_sched": 0}
    monthly_roll: dict[str, dict[str, dict[str, int]]] = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
    monthly_rev: dict[tuple[str, str, str], int] = defaultdict(int)

    def add_event_rec(d: date, pl: str, reg: str, cents: int) -> None:
        m = d.isoformat()[:7]
        monthly_roll[m][pl]["recognized_event"] += cents
        monthly_rev[(m, pl, reg)] += cents

    for txn in txns:
        d = txn.day
        m = d.isoformat()[:7]
        inv_lines = invoices[txn.invoice_id]

        if txn.kind == "charge.succeeded":
            rate = rates[(d.isoformat(), txn.currency)]
            cents = to_usd_cents(txn.amount_minor, txn.currency, rate)
            weights = [(line.line_id, catalog[line.sku].price_on(d) * line.quantity) for line in inv_lines]
            shares = allocate(cents, weights)
            for line in inv_lines:
                item = catalog[line.sku]
                share = shares[line.line_id]
                monthly_roll[m][item.product_line]["billings"] += share

                cur_end = line_service_end[line.line_id]
                if item.recognition == "ratable":
                    if line.service_start <= d:
                        catch_up = sum_interval(share, line.service_start, cur_end, line.service_start, d)
                        if catch_up > 0:
                            add_event_rec(d, item.product_line, line.region, catch_up)
                        rem = share - catch_up
                        if rem > 0:
                            line_pieces[line.line_id].append((rem, d + timedelta(days=1), cur_end))
                    else:
                        line_pieces[line.line_id].append((share, line.service_start, cur_end))
                else:  # point_in_time
                    if line.service_start <= d:
                        add_event_rec(d, item.product_line, line.region, share)
                    else:
                        line_pit[line.line_id].append((share, line.service_start))

        elif txn.kind in ("refund.succeeded", "dispute.lost"):
            rate = rates[(d.isoformat(), txn.currency)]
            cents = to_usd_cents(txn.amount_minor, txn.currency, rate)
            weights = [(line.line_id, catalog[line.sku].price_on(d) * line.quantity) for line in inv_lines]
            shares = allocate(cents, weights)

            for line in inv_lines:
                item = catalog[line.sku]
                line_refund = shares[line.line_id]
                monthly_roll[m][item.product_line]["refunds"] += line_refund

                if item.recognition == "ratable":
                    rem = remaining_after(line_pieces[line.line_id], d)
                    line_pieces[line.line_id] = truncate_pieces_after(line_pieces[line.line_id], d)
                else:
                    rem = sum(c for c, dt in line_pit[line.line_id] if dt > d)
                    line_pit[line.line_id] = [(c, dt) for c, dt in line_pit[line.line_id] if dt <= d]

                add_event_rec(d, item.product_line, line.region, rem - line_refund)

        elif txn.kind == "credit_note.issued":
            rate = rates[(d.isoformat(), txn.currency)]
            cents = to_usd_cents(txn.amount_minor, txn.currency, rate)
            line = lines_by_id[txn.line_id]
            item = catalog[line.sku]

            monthly_roll[m][item.product_line]["credits"] += cents

            if item.recognition == "ratable":
                rem = remaining_after(line_pieces[line.line_id], d)
                line_pieces[line.line_id] = truncate_pieces_after(line_pieces[line.line_id], d)
                reduction = min(cents, rem)
                kept = rem - reduction
                if kept > 0:
                    start_day = max(d + timedelta(days=1), line.service_start)
                    cur_end = line_service_end[line.line_id]
                    line_pieces[line.line_id].append((kept, start_day, cur_end))
            else:
                rem = sum(c for c, dt in line_pit[line.line_id] if dt > d)
                line_pit[line.line_id] = [(c, dt) for c, dt in line_pit[line.line_id] if dt <= d]
                reduction = min(cents, rem)
                kept = rem - reduction
                if kept > 0 and line.service_start > d:
                    line_pit[line.line_id].append((kept, line.service_start))

            if cents > reduction:
                add_event_rec(d, item.product_line, line.region, -(cents - reduction))

        elif txn.kind == "service.extended":
            line = lines_by_id[txn.line_id]
            new_end = txn.new_service_end
            line_service_end[line.line_id] = new_end
            rem = remaining_after(line_pieces[line.line_id], d)
            line_pieces[line.line_id] = truncate_pieces_after(line_pieces[line.line_id], d)
            if rem > 0:
                start_day = max(d + timedelta(days=1), line.service_start)
                line_pieces[line.line_id].append((rem, start_day, new_end))

    # Calculate scheduled recognition up to close_month
    close_m_end = month_range(close_month)[1]
    for lid, pieces in line_pieces.items():
        line = lines_by_id[lid]
        item = catalog[line.sku]
        pl = item.product_line
        reg = line.region
        for tot, s, e in pieces:
            sy, sm = s.year, s.month
            end_limit = min(e, close_m_end)
            ey, em = end_limit.year, end_limit.month
            curr_y, curr_m = sy, sm
            while (curr_y, curr_m) <= (ey, em):
                m_str = f"{curr_y:04d}-{curr_m:02d}"
                ms, me = month_range(m_str)
                amt = sum_interval(tot, s, e, ms, me)
                if amt > 0:
                    monthly_roll[m_str][pl]["recognized_sched"] += amt
                    monthly_rev[(m_str, pl, reg)] += amt
                curr_m += 1
                if curr_m > 12:
                    curr_y += 1
                    curr_m = 1

    for lid, pits in line_pit.items():
        line = lines_by_id[lid]
        item = catalog[line.sku]
        pl = item.product_line
        reg = line.region
        for tot, dt in pits:
            m_str = dt.isoformat()[:7]
            if m_str <= close_month:
                monthly_roll[m_str][pl]["recognized_sched"] += tot
                monthly_rev[(m_str, pl, reg)] += tot

    # Generate sequence of all months from 2025-11 up to close_month
    all_months: list[str] = []
    y, m_num = 2025, 11
    cy, cm = map(int, close_month.split("-"))
    while (y, m_num) <= (cy, cm):
        all_months.append(f"{y:04d}-{m_num:02d}")
        m_num += 1
        if m_num > 12:
            y += 1
            m_num = 1

    # Roll forward balances
    opening_bal: dict[str, int] = defaultdict(int)
    final_rollforward: dict[str, tuple[int, int, int, int, int, int]] = {}

    for m_str in all_months:
        for pl in ("core", "addon", "services"):
            bill = monthly_roll[m_str][pl]["billings"]
            rec = monthly_roll[m_str][pl]["recognized_event"] + monthly_roll[m_str][pl]["recognized_sched"]
            ref = monthly_roll[m_str][pl]["refunds"]
            cred = monthly_roll[m_str][pl]["credits"]
            open_b = opening_bal[pl]
            clos_b = open_b + bill - rec - ref - cred
            opening_bal[pl] = clos_b
            if m_str == close_month:
                final_rollforward[pl] = (open_b, bill, rec, ref, cred, clos_b)

    final_revenue: dict[tuple[str, str], int] = {}
    for pl in ("core", "addon", "services"):
        for reg in ("NA", "EU", "JP", "ME"):
            final_revenue[(pl, reg)] = monthly_rev[(close_month, pl, reg)]

    return CloseResult(revenue=final_revenue, rollforward=final_rollforward)
