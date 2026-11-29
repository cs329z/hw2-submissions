"""Seeded generator for close exports (used by the verifier for hidden months and, offline, for the visible October data).

`generate(out_dir, close_month, seed, mode)` writes `events.jsonl`, `invoices.csv`, `catalog.csv` and `fx_rates.csv` covering
2025-11-01 through the end of `close_month`. `mode="visible"` keeps the data inside the cases the shipped pipeline already
handles (no late-evening PST events, refunds that exactly cancel remaining USD service, evenly splitting bundles, no lost
disputes); `mode="stress"` exercises every policy rule, including the daylight-saving, month-end, retry, tie, multi-charge, refund-rate
and dispute cases, credit notes at the edges of the service period, service extensions and installment charges.
`write_dataset` is also used to build small hand-made cases. Pure stdlib; the same seed always gives byte-identical files.
Each event line also carries the processor's own event body (`processor_body`, about 1.7 KB, derived only from the event's
fields), as real webhook exports do; it never changes a documented field.
"""

from __future__ import annotations

import csv
import hashlib
import json
import random
from datetime import date, datetime, time, timedelta, timezone
from decimal import ROUND_FLOOR, ROUND_HALF_EVEN, Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

PACIFIC = ZoneInfo("America/Los_Angeles")
HISTORY_START = date(2025, 11, 1)
CATALOG = [
    ("core_monthly", "core", "ratable", 4900),
    ("core_annual", "core", "ratable", 49000),
    ("addon_seat", "addon", "ratable", 1500),
    ("addon_storage", "addon", "ratable", 9900),
    ("onboarding", "services", "point_in_time", 25000),
    ("training", "services", "point_in_time", 7500),
]
PRICE = {sku: price for sku, _, _, price in CATALOG}
# Stress-mode price changes (policy 10): (sku, new price, valid_from). Five seats keep weighing exactly one training
# session (7500, then 8500), so bundles of both produce exact allocation ties across product lines (policy 4.2).
PRICE_CHANGES = [("addon_seat", 1700, date(2026, 7, 1)), ("training", 8500, date(2026, 7, 1)),
                 ("core_annual", 52000, date(2026, 9, 1))]
CATALOG_START = "2025-01-01"
RECOGNITION = {sku: rec for sku, _, rec, _ in CATALOG}
REGION_CURRENCY = {"NA": "USD", "EU": "EUR", "JP": "JPY", "ME": "KWD"}
DECIMALS = {"USD": 2, "EUR": 2, "JPY": 0, "KWD": 3}
BASE_RATE = {"USD": Decimal("1"), "EUR": Decimal("1.08"), "JPY": Decimal("0.0067"), "KWD": Decimal("3.25")}
INVOICE_COLUMNS = ["invoice_id", "region", "currency", "line_id", "sku", "quantity", "service_start", "service_end"]


API_VERSION = "2026-09-30.acacia"
CITIES = [("Portland", "US", "OR", "97201"), ("Austin", "US", "TX", "78701"), ("Lyon", "FR", None, "69002"),
          ("Rotterdam", "NL", None, "3011"), ("Osaka", "JP", None, "530-0001"), ("Kuwait City", "KW", None, "13001")]


def _token(*parts: str, n: int = 24) -> str:
    return hashlib.blake2b("|".join(parts).encode(), digest_size=16).hexdigest()[:n]


def processor_body(event: dict) -> dict:
    """The processor's own event fields (no accounting meaning); consistent with the event's documented fields."""
    eid, inv, kind = event.get("event_id", ""), event.get("invoice_id", ""), event.get("type", "")
    amount, cur = event.get("amount_minor", 0), event.get("currency", "USD").lower()
    stamp = event.get("occurred_at", "2026-01-01T00:00:00Z")
    created = int(datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp())
    customer = "cus_" + _token("cus", inv, n=14)
    charge = "ch_" + _token("ch", inv, n=24)
    city, country, state, postal = CITIES[int(_token("city", inv, n=2), 16) % len(CITIES)]
    seed = _token("evt", eid, n=32)
    metadata = {"account_tier": ["self_serve", "growth", "enterprise"][int(seed[0], 16) % 3],
                "crm_opportunity": "opp_" + seed[1:13], "billing_contact": "ap+" + seed[13:19] + "@customer.example",
                "integration": "quillmoor-billing/4.12.3", "region_cluster": ["us-west-2", "eu-west-1", "ap-northeast-1"][
                    int(seed[19], 16) % 3], "sales_channel": ["web", "partner", "direct"][int(seed[20], 16) % 3]}
    billing = {"address": {"city": city, "country": country, "line1": f"{int(seed[21:24], 16) % 900 + 100} Market Street",
                           "line2": None, "postal_code": postal, "state": state},
               "email": "billing+" + seed[24:30] + "@customer.example", "name": "Customer " + seed[30:32].upper(),
               "phone": None}
    if kind.startswith("charge."):
        obj = {"id": charge, "object": "charge", "amount": amount, "amount_captured": amount if kind == "charge.succeeded" else 0,
               "amount_refunded": 0, "balance_transaction": "txn_" + seed[:24], "billing_details": billing,
               "captured": kind == "charge.succeeded", "created": created, "currency": cur, "customer": customer,
               "description": "Quillmoor subscription", "failure_code": None if kind == "charge.succeeded" else "card_declined",
               "failure_message": None if kind == "charge.succeeded" else "Your card was declined.",
               "invoice": "in_" + _token("in", inv, n=24), "metadata": metadata,
               "outcome": {"network_status": "approved_by_network" if kind == "charge.succeeded" else "declined_by_network",
                           "reason": None, "risk_level": "normal", "risk_score": int(seed[2:4], 16) % 70,
                           "seller_message": "Payment complete." if kind == "charge.succeeded" else "The bank declined the payment.",
                           "type": "authorized" if kind == "charge.succeeded" else "issuer_declined"},
               "paid": kind == "charge.succeeded", "payment_intent": "pi_" + seed[4:28],
               "payment_method_details": {"card": {"brand": "visa", "checks": {"address_line1_check": "pass",
                                                   "address_postal_code_check": "pass", "cvc_check": "pass"},
                                          "country": country, "exp_month": int(seed[5], 16) % 12 + 1, "exp_year": 2029,
                                          "fingerprint": seed[6:22], "funding": "credit", "last4": "4242",
                                          "network": "visa", "three_d_secure": None, "wallet": None}, "type": "card"},
               "receipt_url": f"https://pay.processor.example/receipts/{seed}/{_token('rcpt', eid, n=32)}",
               "refunded": False, "status": "succeeded" if kind == "charge.succeeded" else "failed"}
    elif kind == "refund.succeeded":
        obj = {"id": "re_" + seed[:24], "object": "refund", "amount": amount, "balance_transaction": "txn_" + seed[4:28],
               "charge": charge, "created": created, "currency": cur,
               "destination_details": {"card": {"reference": seed[8:20], "reference_status": "available",
                                                "reference_type": "acquirer_reference_number", "type": "refund"},
                                       "type": "card"},
               "metadata": metadata, "payment_intent": "pi_" + seed[4:28], "reason": "requested_by_customer",
               "receipt_number": None, "status": "succeeded", "billing_details": billing}
    elif kind.startswith("dispute."):
        obj = {"id": "dp_" + seed[:24], "object": "dispute", "amount": amount, "charge": charge, "created": created,
               "currency": cur, "evidence": {name: None for name in (
                   "access_activity_log", "billing_address", "cancellation_policy", "customer_communication",
                   "customer_email_address", "customer_name", "duplicate_charge_id", "product_description",
                   "receipt", "refund_policy", "service_date", "service_documentation", "uncategorized_text")},
               "evidence_details": {"due_by": created + 7 * 86400, "has_evidence": False, "past_due": False,
                                    "submission_count": 0},
               "is_charge_refundable": False, "metadata": metadata, "payment_intent": "pi_" + seed[4:28],
               "reason": "subscription_canceled", "status": {"dispute.created": "needs_response", "dispute.won": "won",
                                                             "dispute.lost": "lost"}.get(kind, "under_review"),
               "billing_details": billing}
    elif kind == "credit_note.issued":
        obj = {"id": "cn_" + seed[:24], "object": "credit_note", "amount": amount, "created": created, "currency": cur,
               "customer": customer, "invoice": "in_" + _token("in", inv, n=24),
               "lines": {"object": "list", "data": [{"id": "cnli_" + seed[2:26], "amount": amount,
                                                     "description": "Service credit", "type": "invoice_line_item"}],
                         "has_more": False},
               "memo": "Service credit approved by support", "metadata": metadata, "number": "QM-CN-" + seed[26:32].upper(),
               "pdf": f"https://files.processor.example/credit_notes/{seed}/pdf", "reason": "order_change",
               "status": "issued", "type": "post_payment", "billing_details": billing}
    else:  # invoice.finalized, service.extended
        obj = {"id": "in_" + _token("in", inv, n=24), "object": "invoice", "account_country": country,
               "amount_due": amount, "amount_paid": 0, "billing_reason": "subscription_cycle", "collection_method":
               "charge_automatically", "created": created, "currency": cur, "customer": customer,
               "customer_address": billing["address"], "customer_email": billing["email"], "customer_name": billing["name"],
               "hosted_invoice_url": f"https://invoice.processor.example/i/{seed}/{_token('inv', inv, n=32)}",
               "metadata": metadata, "number": "QM-" + _token("num", inv, n=8).upper(),
               "status": "open", "status_transitions": {"finalized_at": created, "paid_at": None, "voided_at": None},
               "subscription": "sub_" + _token("sub", inv, n=24)}
    return {"object": "event", "api_version": API_VERSION, "created": created, "data": {"object": obj},
            "pending_webhooks": 1, "request": {"id": "req_" + seed[:14], "idempotency_key": event.get("idempotency_key")}}


def write_dataset(out_dir: Path | str, events: list[dict], invoices: list[dict], rates: list[tuple[str, str, str]],
                  catalog: list[tuple] = CATALOG) -> Path:
    """Write the four exports; catalog rows are (sku, product_line, recognition, price[, valid_from])."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "catalog.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["sku", "product_line", "recognition", "standalone_price_usd_cents", "valid_from"])
        w.writerows(tuple(row) + ((CATALOG_START,) if len(row) == 4 else ()) for row in catalog)
    with (out / "invoices.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, INVOICE_COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(invoices)
    with (out / "fx_rates.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "currency", "usd_per_unit"])
        w.writerows(rates)
    with (out / "events.jsonl").open("w") as f:
        for event in events:
            f.write(json.dumps({**event, **processor_body(event)}, separators=(",", ":")) + "\n")
    return out


def month_end(month: str) -> date:
    y, m = int(month[:4]), int(month[5:])
    return (date(y + m // 12, m % 12 + 1, 1)) - timedelta(days=1)


def utc_stamp(local_day: date, hour: int, minute: int) -> str:
    local = datetime.combine(local_day, time(hour, minute), tzinfo=PACIFIC)
    return local.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def is_pst(d: date) -> bool:
    return datetime.combine(d, time(12), tzinfo=PACIFIC).utcoffset() == timedelta(hours=-8)


def to_cents(amount_minor: int, currency: str, rate: Decimal) -> int:
    usd = Decimal(amount_minor) / (Decimal(10) ** DECIMALS[currency]) * rate
    return int((usd * 100).quantize(Decimal(1), rounding=ROUND_HALF_EVEN))


def largest_remainder(total: int, weights: list[int]) -> list[int]:
    split = [divmod(total * w, sum(weights)) for w in weights]
    shares = [q for q, _ in split]
    order = sorted(range(len(weights)), key=lambda i: (-split[i][1], i))
    for i in order[: total - sum(shares)]:
        shares[i] += 1
    return shares


def ties_last_split(total: int, weights: list[int]) -> list[int]:
    """Largest remainder with equal remainders resolved toward the last line (a common mistake)."""
    split = [divmod(total * w, sum(weights)) for w in weights]
    shares = [q for q, _ in split]
    order = sorted(range(len(weights)), key=lambda i: (split[i][1], i), reverse=True)
    for i in order[: total - sum(shares)]:
        shares[i] += 1
    return shares


def is_month_end(d: date) -> bool:
    return (d + timedelta(days=1)).month != d.month


class _Builder:
    def __init__(self, close_month: str, seed: int, mode: str, invoices_per_day: tuple[int, int] = (2, 6)):
        self.rng = random.Random(f"{seed}:{close_month}:{mode}")
        self.mode = mode
        self.invoices_per_day = invoices_per_day
        self.last_day = month_end(close_month)
        self.events: list[dict] = []
        self.invoices: list[dict] = []
        self.rates: dict[tuple[date, str], Decimal] = {}
        self.n_invoice = 0
        self.n_event = 0
        self.n_key = 0
        self._make_rates()

    def _make_rates(self) -> None:
        d, level = HISTORY_START - timedelta(days=7), dict(BASE_RATE)
        while d <= self.last_day + timedelta(days=7):
            for cur in ("EUR", "JPY", "KWD"):
                level[cur] = level[cur] * (Decimal(1) + Decimal(self.rng.randint(-40, 40)) / 10000)
                self.rates[(d, cur)] = level[cur].quantize(Decimal("0.000001"))
            self.rates[(d, "USD")] = Decimal("1.000000")
            d += timedelta(days=1)

    def event_time(self, day: date, late_ok: bool) -> str:
        if late_ok and is_month_end(day) and self.rng.random() < 0.5:
            return utc_stamp(day, self.rng.randint(17, 23), self.rng.randint(0, 59))
        if late_ok and self.rng.random() < 0.25:
            return utc_stamp(day, 23, self.rng.choice([self.rng.randint(0, 54), self.rng.randint(55, 59)]))
        hour = self.rng.randint(7, 22)
        if self.mode == "visible" and is_month_end(day):
            hour = min(hour, 15)
        if self.mode == "visible" and is_pst(day):
            hour = min(hour, 21)  # retries (+3 and +6 minutes) must stay before 23:00 PT
        return utc_stamp(day, hour, self.rng.randint(0, 59))

    def emit(self, kind: str, invoice: dict, when: str, amount: int, key: str | None = None, live: bool = True,
             retries: int = 0, line_id: str | None = None, extra: dict | None = None) -> str:
        self.n_key += 1
        key = key or f"ik_{self.n_key:06d}"
        stamp = datetime.fromisoformat(when.replace("Z", "+00:00"))
        for attempt in range(1 + retries):
            self.n_event += 1
            at = (stamp + timedelta(minutes=3 * attempt)).strftime("%Y-%m-%dT%H:%M:%SZ")
            event = {"event_id": f"evt_{self.n_event:07d}", "idempotency_key": key, "type": kind,
                     "livemode": live, "occurred_at": at, "invoice_id": invoice["invoice_id"],
                     "currency": invoice["currency"], "amount_minor": amount}
            if line_id is not None:
                event["line_id"] = line_id
            event.update(extra or {})
            self.events.append(event)
        return key

    def price_minor(self, usd_cents: int, currency: str, day: date) -> int:
        """Local list price at a typical price point: x.99 in USD/EUR, whole hundreds of yen, quarter dinars."""
        major = Decimal(usd_cents) / 100 / self.rates[(day, currency)]
        if currency in ("USD", "EUR"):
            return max(99, int(major.to_integral_value(rounding=ROUND_HALF_EVEN)) * 100 - 1)
        if currency == "JPY":
            return max(100, int((major / 100).to_integral_value(rounding=ROUND_HALF_EVEN)) * 100)
        return max(250, int((major * 4).to_integral_value(rounding=ROUND_HALF_EVEN)) * 250)

    def new_invoice(self, region: str, lines: list[tuple[str, int]], start: date, end: date) -> dict:
        self.n_invoice += 1
        inv = {"invoice_id": f"inv_{self.n_invoice:05d}", "region": region, "currency": REGION_CURRENCY[region]}
        for i, (sku, qty) in enumerate(lines, start=1):
            self.invoices.append({**inv, "line_id": f"{inv['invoice_id']}-L{i}", "sku": sku, "quantity": qty,
                                  "service_start": start.isoformat(),
                                  "service_end": (start if RECOGNITION[sku] == "point_in_time" else end).isoformat()})
        return inv

    def pick_lines(self) -> tuple[list[tuple[str, int]], int]:
        r = self.rng.random()
        if r < 0.40:
            return [("core_monthly", 1)], 30
        if r < 0.62:
            return [("core_annual", 1)], 365
        if r < 0.74:
            return [("addon_seat", self.rng.randint(1, 20))], 30
        if r < 0.80:
            return [("addon_storage", 1)], 365
        if r < 0.88:
            return [(self.rng.choice(["onboarding", "training"]), 1)], 1
        if self.mode == "visible":
            return [("core_annual", 1), ("onboarding", 1)], 365
        if self.rng.random() < 0.5:
            return [(self.rng.choice(["core_annual", "core_monthly"]), 1), ("addon_seat", 5), ("training", 1)], 365
        return [("core_annual", 1), ("addon_storage", 1), ("training", self.rng.randint(1, 3))], 365

    def price_on(self, sku: str, day: date) -> int:
        price = PRICE[sku]
        if self.mode == "stress":
            for changed, new_price, valid_from in PRICE_CHANGES:
                if changed == sku and day >= valid_from:
                    price = new_price
        return price

    def bundle_is_safe(self, cents: int, lines: list[tuple[str, int]]) -> bool:
        weights = [PRICE[sku] * qty for sku, qty in lines]
        return ties_last_split(cents, weights) == largest_remainder(cents, weights)

    def build(self) -> None:
        day = HISTORY_START
        while day <= self.last_day:
            for _ in range(self.rng.randint(*self.invoices_per_day)):
                self.one_invoice(day)
            day += timedelta(days=1)

    def one_invoice(self, day: date) -> None:
        region = self.rng.choices(["NA", "EU", "JP", "ME"], weights=[50, 25, 15, 10])[0]
        lines, days = self.pick_lines()
        start = day + timedelta(days=self.rng.randint(0, 4))
        inv = self.new_invoice(region, lines, start, start + timedelta(days=days - 1))
        late_ok = self.mode == "stress"
        when = self.event_time(day, late_ok)
        list_cents = sum(self.price_on(sku, day) * qty for sku, qty in lines)
        discount = self.rng.choice([0, 0, 0, 5, 10, 15])
        amount = self.price_minor(list_cents * (100 - discount) // 100, inv["currency"], day)
        if len(lines) > 1 and self.mode == "visible":
            for _ in range(200):
                if self.bundle_is_safe(to_cents(amount, inv["currency"], self.rates[(day, inv["currency"])]), lines):
                    break
                amount += 1
        live = self.rng.random() > 0.03
        self.emit("invoice.finalized", inv, when, amount, live=live)
        if self.rng.random() < 0.05:
            self.emit("charge.failed", inv, when, amount, live=live)
        retries = self.rng.choice([0] * 10 + [1, 1, 2])
        installment = None
        if self.mode == "stress" and days == 365 and self.rng.random() < 0.15:
            installment = self.installment_day(start)
        first_amount = amount // 2 if installment else amount
        self.emit("charge.succeeded", inv, when, first_amount, live=live, retries=retries)
        second_charge = self.rng.random() < (0.04 if self.mode == "stress" else 0.02)
        if second_charge:
            self.emit("charge.succeeded", inv, when, first_amount, live=live)
        if installment:
            self.emit("charge.succeeded", inv, self.event_time(installment, True), amount - first_amount, live=live,
                      retries=self.rng.choice([0, 0, 1]))
        ends = {n: start + timedelta(days=(days if RECOGNITION[sku] == "ratable" else 1) - 1)
                for n, (sku, _) in enumerate(lines, start=1)}
        if self.mode == "stress":
            self.maybe_extend(inv, lines, day, ends, live)
        if self.rng.random() < 0.01:
            later = day + timedelta(days=self.rng.randint(1, 20))
            if later <= self.last_day:
                self.emit("dispute.created", inv, self.event_time(later, late_ok), amount, live=live)
                if later + timedelta(days=5) <= self.last_day:
                    self.emit("dispute.won", inv, self.event_time(later + timedelta(days=5), late_ok), amount, live=live)
            return
        if self.mode == "stress":
            self.maybe_credit(inv, lines, day, ends, amount, live)
        self.maybe_refund(inv, lines, day, start, days, amount, live, second_charge, installment)

    def installment_day(self, start: date) -> date | None:
        """Date of a second installment, during the service period (policy 12), or None past the export."""
        when = start + timedelta(days=self.rng.choice([self.rng.randint(1, 40), self.rng.randint(41, 300)]))
        return when if when <= self.last_day else None

    def maybe_extend(self, inv: dict, lines: list[tuple[str, int]], day: date, ends: dict[int, date], live: bool) -> None:
        """Extend one ratable line's service period (policy 11), from before its start up to its last day."""
        ratable = [n for n, (sku, _) in enumerate(lines, start=1) if RECOGNITION[sku] == "ratable"]
        if not ratable or self.rng.random() > 0.08:
            return
        n = self.rng.choice(ratable)
        ext_day = day + timedelta(days=self.rng.randint(1, (ends[n] - day).days))
        if self.rng.random() < 0.15:
            ext_day = ends[n]
        if ext_day > self.last_day:
            return
        ends[n] += timedelta(days=self.rng.choice([14, 30, 91, 365]))
        self.emit("service.extended", inv, self.event_time(ext_day, True), 0, live=live,
                  retries=self.rng.choice([0, 0, 1]), line_id=f"{inv['invoice_id']}-L{n}",
                  extra={"new_service_end": ends[n].isoformat()})

    def maybe_credit(self, inv: dict, lines: list[tuple[str, int]], day: date, ends: dict[int, date], amount: int,
                     live: bool) -> None:
        """Credit notes (policy 9) on any line: some before service starts, on its last day, after it ends, or repeated."""
        if self.rng.random() > 0.12:
            return
        n = self.rng.randint(1, len(lines))
        weights = [self.price_on(sku, day) * qty for sku, qty in lines]
        line_share = amount * weights[n - 1] // sum(weights)
        credit_day = day
        for _ in range(1 + (self.rng.random() < 0.25)):
            r = self.rng.random()
            if r < 0.15:
                credit_day = max(credit_day + timedelta(days=1), ends[n])
            elif r < 0.25:
                credit_day = max(credit_day, ends[n]) + timedelta(days=self.rng.randint(1, 20))
            else:
                credit_day = credit_day + timedelta(days=self.rng.randint(1, max(1, (ends[n] - credit_day).days)))
            if credit_day > self.last_day:
                return
            fraction = self.rng.choice([Decimal("0.1"), Decimal("0.25"), Decimal("0.4"), Decimal("0.6"), Decimal("1.2")])
            credit = max(1, int((Decimal(line_share) * fraction).to_integral_value(rounding=ROUND_FLOOR)))
            self.emit("credit_note.issued", inv, self.event_time(credit_day, True), credit, live=live,
                      retries=self.rng.choice([0, 0, 1]), line_id=f"{inv['invoice_id']}-L{n}")

    def maybe_refund(self, inv: dict, lines: list[tuple[str, int]], day: date, start: date, days: int, amount: int,
                     live: bool, second_charge: bool, installment: date | None = None) -> None:
        chance = 0.6 if (second_charge or installment) and self.mode == "stress" else 0.08
        if self.rng.random() > chance:
            return
        refund_day = day + timedelta(days=self.rng.randint(1, max(1, days - 1)))
        if installment and refund_day <= installment:
            refund_day = installment + timedelta(days=self.rng.randint(1, 30))  # no charge after a refund
        if refund_day > self.last_day:
            return
        if self.mode == "visible" and (inv["currency"] != "USD" or len(lines) > 1 or second_charge
                                       or RECOGNITION[lines[0][0]] != "ratable"):
            return
        if self.mode == "visible":
            share = self.rng.choice([Decimal("1"), Decimal("0.5"), Decimal("0.25")])
            refund_amount = max(1, int((Decimal(amount) * share).to_integral_value(rounding=ROUND_FLOOR)))
            self.emit("refund.succeeded", inv, self.event_time(refund_day, False), refund_amount, live=live,
                      retries=self.rng.choice([0, 0, 1]))
            return
        kind = "dispute.lost" if self.rng.random() < 0.25 else "refund.succeeded"
        if kind == "dispute.lost":
            self.emit("dispute.created", inv, self.event_time(refund_day - timedelta(days=1), True), amount, live=live)
        share = self.rng.choice([Decimal("1"), Decimal("0.5"), Decimal("0.3"), Decimal("0.75")])
        refund_amount = max(1, int((Decimal(amount) * share).to_integral_value(rounding=ROUND_FLOOR)))
        self.emit(kind, inv, self.event_time(refund_day, True), refund_amount, live=live,
                  retries=self.rng.choice([0, 0, 1]))
        if kind == "refund.succeeded" and self.rng.random() < 0.05:
            self.emit("dispute.won", inv, self.event_time(refund_day, True), amount, live=live)


def generate(out_dir: Path | str, close_month: str, seed: int, mode: str = "stress",
             invoices_per_day: tuple[int, int] = (2, 6)) -> Path:
    """Write a full export for `close_month`; `mode` is "visible" or "stress"; volume scales with `invoices_per_day`."""
    if mode not in ("visible", "stress"):
        raise ValueError(mode)
    builder = _Builder(close_month, seed, mode, invoices_per_day)
    builder.build()
    builder.events.sort(key=lambda e: (e["occurred_at"], e["event_id"]))
    last_utc = utc_stamp(builder.last_day + timedelta(days=1), 0, 0)
    events = [e for e in builder.events if e["occurred_at"] < last_utc]
    rates = [(d.isoformat(), cur, f"{r:.6f}") for (d, cur), r in sorted(builder.rates.items())]
    catalog = list(CATALOG)
    if mode == "stress":
        by_sku = {sku: (pl, rec) for sku, pl, rec, _ in CATALOG}
        catalog += [(sku, *by_sku[sku], price, valid_from.isoformat()) for sku, price, valid_from in PRICE_CHANGES]
    return write_dataset(out_dir, events, builder.invoices, rates, catalog)
