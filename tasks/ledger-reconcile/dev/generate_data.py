"""Generate the March sample and the held-out verifier exports for ledger-reconcile.

Run from the repository root:

    uv run python tasks/ledger-reconcile/dev/generate_data.py

Writes:
  environment/app/data/2026-03/{events.jsonl,rates.csv,expected_report.json}  (agent sees)
  tests/data/<case>/{events.jsonl,rates.csv,expected.json}                   (verifier only)

Exports are Payflow event logs (see environment/app/docs/payflow-events.md).
Every expected report comes from tests/reference.py. Output is deterministic,
because each case has a fixed seed.
"""

import csv
import json
import random
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "tests"))
import reference  # noqa: E402

# Days with no published FX rates besides weekends (US market holidays, 2026).
HOLIDAYS = {
    date(2026, 1, 1), date(2026, 1, 19), date(2026, 2, 16), date(2026, 4, 3),
    date(2026, 5, 25), date(2026, 6, 19), date(2026, 7, 3), date(2026, 9, 7),
    date(2026, 10, 12), date(2026, 11, 11),
}
BASE_RATE = {"EUR": 1.0840, "GBP": 1.2710, "CAD": 0.7390, "JPY": 0.006710, "KWD": 3.2540}
RATE_DECIMALS = {"EUR": 4, "GBP": 4, "CAD": 4, "JPY": 6, "KWD": 4}
EXPONENT = {"usd": 2, "eur": 2, "gbp": 2, "cad": 2, "jpy": 0, "kwd": 3}

RETAIL_PRICES = {
    "usd": ["0.99", "2.49", "4.99", "9.99", "14.99", "19.99", "24.50", "49.00", "79.99", "129.00"],
    "eur": ["1.79", "4.49", "8.99", "17.99", "22.90", "44.00", "74.99", "119.00"],
    "gbp": ["3.99", "7.49", "15.99", "19.50", "39.99", "64.00", "99.00"],
    "cad": ["5.99", "12.49", "21.99", "29.00", "59.99", "149.00"],
    "jpy": ["480", "980", "1480", "2750", "3980", "6480", "12800"],
    "kwd": ["1.250", "2.750", "4.490", "7.125", "12.900", "19.990"],
}
# Whole-unit prices. Times a 4- or 6-decimal rate, these often land exactly on a
# half cent, which is where round-half-up and round-half-even disagree.
ROUND_PRICES = {
    "usd": ["1.00", "5.00", "10.00", "20.00"],
    "eur": ["0.50", "2.50", "10.00", "20.00", "30.00", "50.00"],
    "gbp": ["0.50", "3.00", "10.00", "30.00", "50.00"],
    "cad": ["2.00", "10.00", "30.00"],
    "jpy": ["500", "1000", "3000", "5000", "7000", "15000"],
    "kwd": ["0.500", "1.000", "5.000", "10.000", "30.000"],
}
CARD_BRANDS = ["visa", "mastercard", "amex"]
REASONS = ["fraudulent", "product_not_received", "duplicate", "subscription_canceled"]
DESCRIPTIONS = ["Annual plan", "Monthly plan", "Add-on pack", "Gift card", "Order"]


@dataclass
class Case:
    name: str
    start: date
    end: date
    seed: int
    charges: int
    currency_weights: dict = field(
        default_factory=lambda: {"usd": 45, "eur": 18, "gbp": 12, "cad": 9, "jpy": 10, "kwd": 6}
    )
    prices: dict = field(default_factory=lambda: RETAIL_PRICES)
    customers: int = 60
    refund_rate: float = 0.12
    multi_refund_share: float = 0.35  # refunded charges that get 2-3 partial refunds
    old_charge_refunds: int = 3  # refunds here of charges from earlier exports
    old_prior_share: float = 0.5  # ... whose charge was already partly refunded earlier
    disputes: int = 3
    win_share: float = 0.5  # disputes won (funds reinstated) within the export
    old_reinstated: int = 1  # reinstatements here of funds withdrawn in earlier exports
    test_events: int = 6
    redeliveries: int = 4
    busy_days: tuple = ()  # dates that get extra non-USD charges


def ts(moment):
    return int(moment.timestamp())


def to_minor(price, currency):
    return int(Decimal(price).scaleb(EXPONENT[currency]))


class Builder:
    def __init__(self, case):
        self.case = case
        self.rng = random.Random(case.seed)
        self.ids = set()
        self.events = []
        self.customers = [self.new_id("cus", 6) for _ in range(case.customers)]
        self.window_end = datetime(case.end.year, case.end.month, case.end.day,
                                   tzinfo=timezone.utc) + timedelta(days=1)

    def new_id(self, prefix, digits=10):
        while True:
            candidate = f"{prefix}_{self.rng.randrange(16**digits):0{digits}x}"
            if candidate not in self.ids:
                self.ids.add(candidate)
                return candidate

    def moment(self, day, lo_hour=0, hi_hour=24):
        start = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
        return start + timedelta(seconds=self.rng.randrange(lo_hour * 3600, hi_hour * 3600))

    def in_window(self, moment):
        return moment < self.window_end

    def emit(self, kind, moment, obj, previous=None, live=True):
        event = {"id": self.new_id("evt", 24), "object": "event", "type": kind,
                 "created": ts(moment), "livemode": live, "api_version": "2026-01-15",
                 "data": {"object": obj}}
        if previous is not None:
            event["data"]["previous_attributes"] = previous
        self.events.append(event)

    def new_charge(self, created, currency=None, live=True):
        rng = self.rng
        currency = currency or rng.choices(list(self.case.currency_weights),
                                           list(self.case.currency_weights.values()))[0]
        return {"id": self.new_id("ch"), "amount": to_minor(rng.choice(self.case.prices[currency]), currency),
                "currency": currency, "customer": rng.choice(self.customers), "created": created,
                "refunded_total": 0, "live": live, "brand": rng.choice(CARD_BRANDS),
                "last4": f"{rng.randrange(10000):04d}", "description": rng.choice(DESCRIPTIONS)}

    def charge_obj(self, c, metadata=None):
        return {"id": c["id"], "object": "charge", "amount": c["amount"],
                "amount_refunded": c["refunded_total"],
                "refunded": c["refunded_total"] == c["amount"], "currency": c["currency"],
                "customer": c["customer"], "created": ts(c["created"]), "status": "succeeded",
                "description": c["description"], "metadata": metadata or {},
                "payment_method_details": {"card": {"brand": c["brand"], "last4": c["last4"]}}}

    def refund(self, c, amount, moment):
        before = c["refunded_total"]
        c["refunded_total"] += amount
        previous = {"amount_refunded": before}
        if c["refunded_total"] == c["amount"]:
            previous["refunded"] = False
        self.emit("charge.refunded", moment, self.charge_obj(c), previous, live=c["live"])

    def dispute_obj(self, dispute_id, c, status, opened):
        return {"id": dispute_id, "object": "dispute", "amount": c["amount"],
                "currency": c["currency"], "charge": c["id"], "reason": self.rng.choice(REASONS),
                "status": status, "created": ts(opened)}


def refund_plan(rng, amount, steps):
    """Split part or all of `amount` into `steps` positive partial refunds."""
    if steps == 1:
        return [amount if rng.random() < 0.6 or amount < 2 else max(1, amount // 2)]
    total = amount if rng.random() < 0.5 else max(steps, amount * rng.randrange(40, 90) // 100)
    cuts = sorted(rng.sample(range(1, total), steps - 1)) if total > steps else list(range(1, steps))
    parts = [b - a for a, b in zip([0] + cuts, cuts + [total])]
    return [p for p in parts if p > 0]


def generate(case):
    b = Builder(case)
    rng = b.rng
    days = [case.start + timedelta(days=i) for i in range((case.end - case.start).days + 1)]

    charges = []
    for _ in range(case.charges):
        charges.append(b.new_charge(b.moment(rng.choice(days))))
    for day in case.busy_days:
        for _ in range(12):
            charges.append(b.new_charge(b.moment(day, 9, 17),
                                        rng.choice(["eur", "gbp", "cad", "jpy", "kwd"])))
    for _ in range(case.test_events):
        charges.append(b.new_charge(b.moment(rng.choice(days)), live=False))
    for c in charges:
        b.emit("charge.succeeded", c["created"], b.charge_obj(c), live=c["live"])

    # Metadata-only updates: no money moves.
    for c in charges:
        if rng.random() < 0.1:
            when = c["created"] + timedelta(hours=rng.randrange(1, 72))
            if b.in_window(when):
                b.emit("charge.updated", when, b.charge_obj(c, {"order_id": b.new_id("ord", 8)}),
                       {"metadata": {}}, live=c["live"])

    # Refunds of charges in this export, sometimes in several partial steps.
    for c in charges:
        if rng.random() >= (case.refund_rate if c["live"] else 0.5):
            continue
        steps = rng.choice([2, 3]) if rng.random() < case.multi_refund_share else 1
        when = c["created"]
        for amount in refund_plan(rng, c["amount"], steps):
            when = when + timedelta(hours=rng.randrange(2, 240))
            if not b.in_window(when):
                break
            b.refund(c, amount, when)

    # Refunds of charges from earlier exports; some were already partly refunded.
    for _ in range(case.old_charge_refunds):
        c = b.new_charge(b.moment(case.start - timedelta(days=rng.randrange(3, 46))))
        if rng.random() < case.old_prior_share and c["amount"] >= 3:
            c["refunded_total"] = max(1, c["amount"] // 3)
        remaining = c["amount"] - c["refunded_total"]
        amount = remaining if rng.random() < 0.5 or remaining < 2 else remaining // 2
        b.refund(c, amount, b.moment(rng.choice(days)))

    # Disputes: funds withdrawn, and sometimes reinstated after a win.
    candidates = [c for c in charges if c["live"] and c["refunded_total"] == 0]
    for c in rng.sample(candidates, min(case.disputes, len(candidates))):
        opened = c["created"] + timedelta(hours=rng.randrange(24, 480))
        if not b.in_window(opened):
            continue
        dispute_id = b.new_id("dp")
        b.emit("charge.dispute.created", opened, b.dispute_obj(dispute_id, c, "needs_response", opened))
        b.emit("charge.dispute.funds_withdrawn", opened + timedelta(minutes=rng.randrange(1, 30)),
               b.dispute_obj(dispute_id, c, "needs_response", opened))
        closed = opened + timedelta(days=rng.randrange(5, 40))
        if not b.in_window(closed):
            continue
        won = rng.random() < case.win_share
        status = "won" if won else "lost"
        if won:
            b.emit("charge.dispute.funds_reinstated", closed, b.dispute_obj(dispute_id, c, status, opened))
        b.emit("charge.dispute.closed", closed + timedelta(minutes=rng.randrange(1, 30)),
               b.dispute_obj(dispute_id, c, status, opened))
    for _ in range(case.old_reinstated):
        c = b.new_charge(b.moment(case.start - timedelta(days=rng.randrange(20, 50))))
        opened = c["created"] + timedelta(days=rng.randrange(2, 10))
        dispute_id = b.new_id("dp")
        b.emit("charge.dispute.funds_reinstated", b.moment(rng.choice(days)),
               b.dispute_obj(dispute_id, c, "won", opened))

    # Unrelated activity: payouts and new customers.
    for day in days[::7]:
        b.emit("payout.paid", b.moment(day, 6, 8),
               {"id": b.new_id("po"), "object": "payout", "amount": rng.randrange(200000, 900000),
                "currency": "usd", "arrival_date": ts(b.moment(day)) + 2 * 86400})
    for customer in rng.sample(b.customers, min(8, len(b.customers))):
        b.emit("customer.created", b.moment(rng.choice(days)),
               {"id": customer, "object": "customer", "email": f"{customer}@example.com"})

    # Exports are roughly, but not strictly, in time order, and some events repeat.
    events = sorted(b.events, key=lambda e: (e["created"], e["id"]))
    for i in range(len(events)):
        if rng.random() < 0.2:
            j = min(len(events) - 1, i + rng.randrange(1, 8))
            events[i], events[j] = events[j], events[i]
    for _ in range(case.redeliveries):
        i = rng.randrange(len(events) - 1)
        events.insert(rng.randrange(i + 1, len(events) + 1), events[i])

    return events, make_rates(rng, case.start - timedelta(days=60), case.end)


def make_rates(rng, first, last):
    level = {c: BASE_RATE[c] * (1 + rng.uniform(-0.03, 0.03)) for c in BASE_RATE}
    rows = []
    day = first
    while day <= last:
        if day.weekday() < 5 and day not in HOLIDAYS:
            for currency in BASE_RATE:
                level[currency] *= 1 + rng.gauss(0, 0.004)
                rows.append([day.isoformat(), currency, f"{level[currency]:.{RATE_DECIMALS[currency]}f}"])
        day += timedelta(days=1)
    return rows


def write_case(directory, events, rates, expected_name):
    directory.mkdir(parents=True, exist_ok=True)
    with open(directory / "events.jsonl", "w") as f:
        for event in events:
            f.write(json.dumps(event, separators=(",", ":")) + "\n")
    with open(directory / "rates.csv", "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["date", "currency", "usd_per_unit"])
        writer.writerows(rates)
    report = reference.compute_report(directory / "events.jsonl", directory / "rates.csv")
    (directory / expected_name).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return report


# The sample never shows KWD, multi-step or previously-started refunds, won
# disputes, holidays or exact half cents. Every one of those is in the spec or
# docs, and the held-out exports exercise them.
SAMPLE = Case("2026-03", date(2026, 3, 1), date(2026, 3, 31), seed=3031, charges=70,
              customers=40, currency_weights={"usd": 45, "eur": 20, "gbp": 15, "cad": 10, "jpy": 10},
              multi_refund_share=0.0, old_prior_share=0.0, disputes=2, win_share=0.0,
              old_reinstated=0, test_events=4, redeliveries=3)

HELD_OUT = [
    # A typical month with Good Friday (no rates on Apr 3).
    Case("2026-04-monthly", date(2026, 4, 1), date(2026, 4, 30), seed=404, charges=160),
    # Many customers paying in Kuwaiti dinar (three-decimal minor unit).
    Case("2026-05-kwd-customers", date(2026, 5, 1), date(2026, 5, 31), seed=505, charges=140,
         currency_weights={"usd": 30, "eur": 10, "jpy": 15, "kwd": 45}),
    # Lots of disputes, won and lost, plus Juneteenth and the weekend after it.
    Case("2026-06-disputes", date(2026, 6, 1), date(2026, 6, 30), seed=606, charges=150,
         disputes=16, win_share=0.6, old_reinstated=3,
         busy_days=(date(2026, 6, 19), date(2026, 6, 20), date(2026, 6, 21))),
    # Whole-unit prices, so many conversions land exactly on half a cent.
    Case("2026-07-round-amounts", date(2026, 7, 1), date(2026, 7, 31), seed=707, charges=250,
         prices=ROUND_PRICES, multi_refund_share=0.0,
         currency_weights={"usd": 10, "eur": 25, "gbp": 20, "cad": 10, "jpy": 25, "kwd": 10}),
    # Heavy partial refunding, including charges partly refunded in earlier exports.
    Case("2026-08-partial-refunds", date(2026, 8, 1), date(2026, 8, 31), seed=808, charges=140,
         refund_rate=0.3, multi_refund_share=0.7, old_charge_refunds=10, old_prior_share=0.8),
    # A full quarter: refunds and dispute outcomes land in later months than their charges.
    Case("2026-q3-quarterly", date(2026, 7, 1), date(2026, 9, 30), seed=909, charges=330,
         customers=120, disputes=8, refund_rate=0.15),
    # Another month, with the Columbus Day rate gap and extra non-USD activity that day.
    Case("2026-10-mixed", date(2026, 10, 1), date(2026, 10, 31), seed=1010, charges=170,
         busy_days=(date(2026, 10, 12),)),
]


def main():
    events, rates = generate(SAMPLE)
    report = write_case(TASK / "environment" / "app" / "data" / SAMPLE.name, events, rates,
                        "expected_report.json")
    print(f"sample {SAMPLE.name}: {len(events)} events, months {sorted(report)}")
    for case in HELD_OUT:
        events, rates = generate(case)
        report = write_case(TASK / "tests" / "data" / case.name, events, rates, "expected.json")
        print(f"held-out {case.name}: {len(events)} events, months {sorted(report)}")


if __name__ == "__main__":
    main()
