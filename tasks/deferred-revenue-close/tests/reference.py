"""Reference close computed directly from /app/docs/revenue_policy.md (used only by the verifier).

Written independently of the shipped `close` package. `close_month(data_dir, month)` reads the four exports and applies the
policy rules in order (1 events, 2 dates, 3 conversion, 4 and 10 allocation, 5 and 12 schedules, 6 cancellations, 9
credit notes, 11 extensions, 8 aggregation). A line's
schedule for one charge is kept in closed form (T cents over N days, the first T mod N days one cent higher), so any date
range's amount and every cancellation are O(1); the whole close is O(events + lines). Pure stdlib, deterministic.
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_EVEN, Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

PACIFIC = ZoneInfo("America/Los_Angeles")
DECIMALS = {"USD": 2, "EUR": 2, "JPY": 0, "KWD": 3}
PRODUCT_LINES = ["core", "addon", "services"]
REGIONS = ["NA", "EU", "JP", "ME"]
CHARGE_TYPES = {"charge.succeeded"}
REFUND_TYPES = {"refund.succeeded", "dispute.lost"}
CREDIT_TYPE = "credit_note.issued"
EXTEND_TYPE = "service.extended"


@dataclass
class Segment:
    """`sign` × (base cents per day on start..end, plus one cent on start..extra_end).

    Days before `shown_from` were already recognised as a catch-up (policy 12.2) and count as zero here.
    """
    start: date
    end: date
    base: int
    extra_end: date  # last day with the extra cent; start - 1 day when there is none
    sign: int = 1
    shown_from: date | None = None

    def amount(self, first: date, last: date) -> int:
        lo, hi = max(first, self.start, self.shown_from or self.start), min(last, self.end)
        if lo > hi:
            return 0
        extra_hi = min(hi, self.extra_end)
        return self.sign * (self.base * ((hi - lo).days + 1) + max(0, (extra_hi - lo).days + 1))


@dataclass
class Line:
    line_id: str
    invoice_id: str
    product_line: str
    region: str
    ratable: bool
    sku: str
    quantity: int
    start: date
    end: date
    segments: list[Segment] = field(default_factory=list)


def pacific_date(occurred_at: str) -> date:
    return datetime.fromisoformat(occurred_at.replace("Z", "+00:00")).astimezone(PACIFIC).date()


def to_usd_cents(amount_minor: int, currency: str, rate: Decimal) -> int:
    usd = Decimal(amount_minor) / (Decimal(10) ** DECIMALS[currency]) * rate
    return int((usd * 100).quantize(Decimal(1), rounding=ROUND_HALF_EVEN))


def allocate(total: int, lines: list[Line], weights: list[int]) -> list[int]:
    """Largest-remainder split of `total` cents over `lines` (already sorted by line_id) by `weights`."""
    weight_sum = sum(weights)
    # Exact integer arithmetic: equal fractional parts must tie (and fall to line_id), which Decimal rounding can break.
    quotients = [divmod(total * w, weight_sum) for w in weights]
    shares = [q for q, _ in quotients]
    order = sorted(range(len(lines)), key=lambda i: (-quotients[i][1], lines[i].line_id))
    for i in order[: total - sum(shares)]:
        shares[i] += 1
    return shares


def segment(total: int, start: date, end: date, sign: int = 1) -> Segment:
    days = (end - start).days + 1
    base, extra = divmod(total, days)
    return Segment(start, end, base, start + timedelta(days=extra - 1), sign)


def month_bounds(month: str) -> tuple[date, date]:
    y, m = int(month[:4]), int(month[5:])
    first = date(y, m, 1)
    return first, date(y + m // 12, m % 12 + 1, 1) - timedelta(days=1)


EVENT_FIELDS = ("event_id", "idempotency_key", "type", "livemode", "occurred_at", "invoice_id", "currency", "amount_minor",
                "line_id", "new_service_end")


def load_events(data_dir: Path) -> list[dict]:
    first: dict[str, dict] = {}
    with (data_dir / "events.jsonl").open() as f:
        for raw in f:
            if not raw.strip():
                continue
            full = json.loads(raw)
            event = {name: full[name] for name in EVENT_FIELDS if name in full}  # drop the processor's event body
            if event["livemode"] is not True:
                continue
            key = event["idempotency_key"]
            rank = (event["occurred_at"], event["event_id"])
            if key not in first or rank < (first[key]["occurred_at"], first[key]["event_id"]):
                first[key] = event
    return sorted(first.values(), key=lambda e: (e["occurred_at"], e["event_id"]))


def close_month(data_dir: Path | str, month: str) -> tuple[str, str]:
    """Return (revenue_csv_text, deferred_csv_text) for close month `month` (YYYY-MM)."""
    data_dir = Path(data_dir)
    first_day, last_day = month_bounds(month)
    kinds: dict[str, tuple[str, str]] = {}
    prices: dict[str, list[tuple[date, int]]] = defaultdict(list)
    with (data_dir / "catalog.csv").open() as f:
        for row in csv.DictReader(f):
            kinds[row["sku"]] = (row["product_line"], row["recognition"])
            prices[row["sku"]].append((date.fromisoformat(row["valid_from"]), int(row["standalone_price_usd_cents"])))
    for periods in prices.values():
        periods.sort()

    def price_on(sku: str, d: date) -> int:
        return [price for valid_from, price in prices[sku] if valid_from <= d][-1]

    with (data_dir / "fx_rates.csv").open() as f:
        rates = {(row["date"], row["currency"]): Decimal(row["usd_per_unit"]) for row in csv.DictReader(f)}
    lines_by_invoice: dict[str, list[Line]] = defaultdict(list)
    line_by_id: dict[str, Line] = {}
    with (data_dir / "invoices.csv").open() as f:
        for row in csv.DictReader(f):
            product_line, recognition = kinds[row["sku"]]
            line = Line(line_id=row["line_id"], invoice_id=row["invoice_id"], product_line=product_line,
                        region=row["region"], ratable=recognition == "ratable", sku=row["sku"],
                        quantity=int(row["quantity"]), start=date.fromisoformat(row["service_start"]),
                        end=date.fromisoformat(row["service_end"]))
            lines_by_invoice[row["invoice_id"]].append(line)
            line_by_id[line.line_id] = line
    for lines in lines_by_invoice.values():
        lines.sort(key=lambda line: line.line_id)

    kinds_out = ("billings", "recognized", "refunds", "credits")
    in_month = {pl: dict.fromkeys(kinds_out, 0) for pl in PRODUCT_LINES}
    before = {pl: dict.fromkeys(kinds_out, 0) for pl in PRODUCT_LINES}
    revenue: dict[tuple[str, str], int] = defaultdict(int)

    def book(kind: str, d: date, line: Line, cents: int) -> None:
        if first_day <= d <= last_day:
            in_month[line.product_line][kind] += cents
            if kind == "recognized":
                revenue[(line.product_line, line.region)] += cents
        elif d < first_day:
            before[line.product_line][kind] += cents

    def remaining_after(line: Line, d: date) -> int:
        return sum(seg.amount(d + timedelta(days=1), seg.end) for seg in line.segments)

    for event in load_events(data_dir):
        if event["type"] not in CHARGE_TYPES | REFUND_TYPES | {CREDIT_TYPE, EXTEND_TYPE}:
            continue
        day = pacific_date(event["occurred_at"])
        if event["type"] == EXTEND_TYPE:
            line = line_by_id[event["line_id"]]
            remaining = remaining_after(line, day)
            for seg in line.segments:
                seg.end = min(seg.end, day)
            line.end = date.fromisoformat(event["new_service_end"])
            if remaining:
                line.segments.append(segment(remaining, max(day + timedelta(days=1), line.start), line.end))
            continue
        cents = to_usd_cents(int(event["amount_minor"]), event["currency"], rates[(day.isoformat(), event["currency"])])
        if event["type"] == CREDIT_TYPE:
            line = line_by_id[event["line_id"]]
            remaining = remaining_after(line, day)
            reduction = min(cents, remaining)
            for seg in line.segments:
                seg.end = min(seg.end, day)
            if remaining - reduction:
                first = max(day + timedelta(days=1), line.start)
                line.segments.append(segment(remaining - reduction, first, line.end if line.ratable else line.start))
            book("credits", day, line, cents)
            book("recognized", day, line, -(cents - reduction))
            continue
        lines = lines_by_invoice[event["invoice_id"]]
        shares = allocate(cents, lines, [price_on(line.sku, day) * line.quantity for line in lines])
        if event["type"] in CHARGE_TYPES:
            for line, share in zip(lines, shares):
                book("billings", day, line, share)
                seg = segment(share, line.start, line.end if line.ratable else line.start)
                caught_up = seg.amount(seg.start, day)
                if caught_up:
                    book("recognized", day, line, caught_up)
                    seg.shown_from = day + timedelta(days=1)
                line.segments.append(seg)
            continue
        for line, share in zip(lines, shares):
            remaining = remaining_after(line, day)
            for seg in line.segments:
                seg.end = min(seg.end, day)
            book("refunds", day, line, share)
            book("recognized", day, line, remaining - share)

    for lines in lines_by_invoice.values():
        for line in lines:
            for seg in line.segments:
                if seg.start <= last_day:
                    cents_in = seg.amount(first_day, last_day)
                    if cents_in:
                        in_month[line.product_line]["recognized"] += cents_in
                        revenue[(line.product_line, line.region)] += cents_in
                if seg.start < first_day:
                    before[line.product_line]["recognized"] += seg.amount(seg.start, first_day - timedelta(days=1))

    revenue_rows = ["product_line,region,recognized_usd_cents"]
    for pl in PRODUCT_LINES:
        for region in REGIONS:
            revenue_rows.append(f"{pl},{region},{revenue[(pl, region)]}")
    deferred_rows = ["product_line,opening_usd_cents,billings_usd_cents,recognized_usd_cents,refunds_usd_cents,"
                     "credits_usd_cents,closing_usd_cents"]
    for pl in PRODUCT_LINES:
        b, m = before[pl], in_month[pl]
        opening = b["billings"] - b["recognized"] - b["refunds"] - b["credits"]
        closing = opening + m["billings"] - m["recognized"] - m["refunds"] - m["credits"]
        deferred_rows.append(f"{pl},{opening},{m['billings']},{m['recognized']},{m['refunds']},{m['credits']},{closing}")
    return "\n".join(revenue_rows) + "\n", "\n".join(deferred_rows) + "\n"
