#!/usr/bin/env python3
"""Generate a synthetic Ledgerly v1 database with realistic data problems.

Usage: python3 generate_v1.py <out.db> --seed N --customers N [--rare]

Deterministic for a given (seed, customers, rare). The environment build uses it
once to create /app/data/ledgerly_v1.db (seed 1, without --rare); the verifier
uses an identical copy to create fresh databases from other seeds, with --rare.

Every data problem described in MIGRATION.md is forced to appear at least once
in every generated database, on top of the randomly occurring ones, except the
"rare" ones (3-decimal currencies, 12-hour and fractional-second timestamps,
offsets without a colon, payment terms, European number notation, zones with
30/45-minute offsets, refunds of duplicate payments, missing exchange rates),
which appear only with --rare. The snapshot is a sample; the spec is the contract.
"""

from __future__ import annotations

import argparse
import random
import sqlite3
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

V1_SCHEMA = """
CREATE TABLE customers (
    id INTEGER PRIMARY KEY, name TEXT, email TEXT, created_at TEXT, timezone TEXT, status TEXT
);
CREATE TABLE invoices (
    id INTEGER PRIMARY KEY, customer_id INTEGER, number TEXT, currency TEXT,
    issued_on TEXT, due_on TEXT, status TEXT, total TEXT
);
CREATE TABLE invoice_lines (
    id INTEGER PRIMARY KEY, invoice_id INTEGER, description TEXT, quantity TEXT,
    unit_price TEXT, discount_pct TEXT, tax_rate TEXT
);
CREATE TABLE payments (
    id INTEGER PRIMARY KEY, invoice_id INTEGER, customer_id INTEGER, currency TEXT, amount TEXT,
    received_at TEXT, method TEXT
);
CREATE TABLE refunds (
    id INTEGER PRIMARY KEY, payment_id INTEGER, amount TEXT, refunded_at TEXT
);
CREATE TABLE credit_notes (
    id INTEGER PRIMARY KEY, invoice_id INTEGER, amount TEXT, issued_on TEXT
);
CREATE TABLE fx_rates (
    id INTEGER PRIMARY KEY, currency TEXT, rate_date TEXT, rate TEXT
);
"""

FIRST = ["Ada", "Ben", "Chloe", "Dev", "Elena", "Farid", "Grace", "Hiro", "Ines", "Jonas",
         "Kemi", "Liam", "Maya", "Noor", "Omar", "Priya", "Quinn", "Rosa", "Sven", "Tara",
         "Uma", "Victor", "Wen", "Ximena", "Yusuf", "Zoe"]
LAST = ["Abara", "Becker", "Costa", "Dubois", "Eriksen", "Fischer", "Garcia", "Huang", "Ito",
        "Jensen", "Kowalski", "Lopez", "Moreau", "Nakamura", "Okafor", "Patel", "Quist",
        "Rossi", "Silva", "Tanaka", "Ueda", "Varga", "Weber", "Xu", "Yilmaz", "Zhang"]
DOMAINS = ["example.com", "mail.test", "studio.test", "acme.test", "corp.test"]
TIMEZONES = ["America/New_York", "America/Los_Angeles", "America/Chicago", "Europe/London",
             "Europe/Berlin", "Asia/Tokyo", "Australia/Sydney", "UTC"]
RARE_TIMEZONES = ["Asia/Kuwait", "Asia/Bahrain", "Australia/Lord_Howe", "Asia/Kathmandu"]
CURRENCY_FOR_TZ = {"Europe/London": "GBP", "Europe/Berlin": "EUR", "Asia/Tokyo": "JPY",
                   "Asia/Kuwait": "KWD", "Asia/Bahrain": "BHD"}
SYMBOL = {"USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥"}
MINOR_DIGITS = {"USD": 2, "EUR": 2, "GBP": 2, "JPY": 0, "KWD": 3, "BHD": 3}
SERVICES = ["Consulting", "Design review", "Hosting (monthly)", "Support plan", "Workshop",
            "Logo design", "Copywriting", "Data cleanup", "Training session", "License seat"]
METHOD_SPELLINGS = {
    "card": ["card", "Card", "credit card", "VISA", "Mastercard", " card "],
    "ach": ["ach", "ACH", "bank transfer", "Bank Transfer"],
    "wire": ["wire", "Wire", "WIRE "],
    "check": ["check", "Cheque", "CHECK"],
}
TAX_CHOICES = {"USD": ["0", "8.25", "7.25", "6"], "EUR": ["19", "7", "21"], "GBP": ["20", "5"],
               "JPY": ["10", "8"], "KWD": ["0", "5"], "BHD": ["10", "0"]}
FX_START = {"EUR": Decimal("1.08"), "GBP": Decimal("1.26"), "JPY": Decimal("0.0072"),
            "KWD": Decimal("3.25"), "BHD": Decimal("2.65")}
FX_PLACES = {"EUR": 4, "GBP": 4, "JPY": 6, "KWD": 4, "BHD": 4}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Local wall-clock times that are ambiguous (fall back) or nonexistent (spring forward).
DST_EDGE_TIMES = {
    "America/New_York": ["2023-11-05 01:30:00", "2023-03-12 02:30:00", "2022-11-06 01:05:00"],
    "America/Chicago": ["2023-11-05 01:45:00", "2024-03-10 02:15:00"],
    "America/Los_Angeles": ["2022-11-06 01:20:00", "2023-03-12 02:10:00"],
    "Europe/London": ["2022-10-30 01:15:00", "2024-03-31 01:30:00"],
    "Europe/Berlin": ["2023-10-29 02:40:00", "2023-03-26 02:30:00"],
    "Australia/Sydney": ["2023-04-02 02:30:00", "2023-10-01 02:30:00"],
}
# Lord Howe Island moves its clocks by 30 minutes (rare only).
RARE_DST_EDGE_TIMES = {"Australia/Lord_Howe": ["2023-04-02 01:45:00", "2023-10-01 02:15:00"]}


def to_minor(amount: Decimal, currency: str) -> int:
    return int((amount * 10 ** MINOR_DIGITS[currency]).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def half_up(x: Decimal) -> int:
    return int(x.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def invoice_total(lines: list[tuple[int, int]]) -> int:
    """Subtotal plus tax rounded once per rate group (MIGRATION.md 2.5)."""
    bases: dict[int, int] = {}
    for amount, bp in lines:
        bases[bp] = bases.get(bp, 0) + amount
    return sum(bases.values()) + sum(half_up(Decimal(b * bp) / 10000) for bp, b in bases.items())


class Gen:
    def __init__(self, seed: int, n_customers: int, rare: bool = False) -> None:
        self.r = random.Random(seed)
        self.n = n_customers
        self.rare = rare
        self.customers: list[list] = []
        self.invoices: list[list] = []
        self.lines: list[list] = []
        self.payments: list[list] = []
        self.refunds: list[list] = []
        self.credit_notes: list[list] = []
        self.fx: list[list] = []
        self._ids = {"c": 0, "i": 0, "l": 0, "p": 0, "r": 0, "n": 0, "x": 0}
        self.cust_meta: dict[int, dict] = {}
        self.pay_meta: dict[int, dict] = {}  # payment id -> amount_minor, instant, tz, currency
        self.forced_cids: set[int] = set()  # hand-made allocation scenarios (never hand-edited)
        self.dup_ids: set[int] = set()  # webhook duplicates of referenced payments

    def next_id(self, kind: str) -> int:
        self._ids[kind] += self.r.choice([1, 1, 1, 2, 3])  # gaps, like a real table
        return self._ids[kind]

    # ---- formatting helpers -------------------------------------------------

    def fmt_instant(self, instant: datetime, tz_name: str, forced: str | None = None) -> str:
        """Write a UTC instant in one of the v1 timestamp formats (lossless for whole minutes)."""
        if forced:
            style = forced
        elif self.rare:
            style = self.r.choices(
                ["space", "t", "us", "z", "offset", "epoch", "ampm", "frac_z", "frac_local", "offset_nocolon"],
                weights=[22, 15, 10, 10, 8, 10, 8, 6, 5, 6])[0]
        else:
            style = self.r.choices(["space", "t", "us", "z", "offset", "epoch"], weights=[30, 20, 15, 12, 10, 13])[0]
        local = instant.astimezone(ZoneInfo(tz_name))
        if style == "space":
            return local.strftime("%Y-%m-%d %H:%M:%S")
        if style == "t":
            return local.strftime("%Y-%m-%dT%H:%M:%S")
        if style == "us":
            return local.strftime("%m/%d/%Y %H:%M")
        if style == "ampm":
            hour12 = local.hour % 12 or 12
            suffix = "AM" if local.hour < 12 else "PM"
            if self.r.random() < 0.2:
                suffix = suffix.lower()
            return f"{local.strftime('%m/%d/%Y')} {hour12:02d}:{local.minute:02d} {suffix}"
        if style == "z":
            return instant.strftime("%Y-%m-%dT%H:%M:%SZ")
        if style in ("frac_z", "frac_local"):
            frac = self.r.choice(["5", "75", "999", "250000", "6", "1"])
            if style == "frac_z":
                return instant.strftime("%Y-%m-%dT%H:%M:%S") + f".{frac}Z"
            return local.strftime(self.r.choice(["%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"])) + f".{frac}"
        if style in ("offset", "offset_nocolon"):
            minutes = self.r.choice([-420, -300, 0, 60, 120, 300, 540] + ([330, 345, -570] if self.rare else []))
            shifted = instant.astimezone(timezone(timedelta(minutes=minutes)))
            sign = "+" if minutes >= 0 else "-"
            hh, mm = divmod(abs(minutes), 60)
            sep = "" if style == "offset_nocolon" else ":"
            return shifted.strftime("%Y-%m-%dT%H:%M:%S") + f"{sign}{hh:02d}{sep}{mm:02d}"
        return str(int(instant.timestamp()))

    def fmt_date(self, d: date) -> str:
        style = self.r.choices(["iso", "us", "text"], weights=[55, 25, 20])[0]
        if style == "iso":
            return d.isoformat()
        if style == "us":
            return d.strftime("%m/%d/%Y")
        day = str(d.day) if self.r.random() < 0.5 else f"{d.day:02d}"
        return f"{day} {MONTHS[d.month - 1]} {d.year}"

    def fmt_money(self, amount: Decimal, currency: str, places: int | None = None,
                  european: bool | None = None) -> str:
        if places is None:
            places = MINOR_DIGITS[currency]
        sign = "-" if amount < 0 else ""
        amount = abs(amount)
        grouped = self.r.random() < 0.5
        number = f"{amount:,.{places}f}" if grouped else f"{amount:.{places}f}"
        if european is None:
            european = self.rare and places == 2 and self.r.random() < 0.15
        if european:  # swap separators: 1,234.50 -> 1.234,50
            number = number.replace(",", "_").replace(".", ",").replace("_", ".")
        number = sign + number
        styles = ["plain", "symbol", "code_after", "code_before"] if currency in SYMBOL else \
                 ["plain", "code_after", "code_before"]
        style = self.r.choices(styles, weights=[35, 35, 15, 15][:len(styles)])[0]
        if style == "symbol":
            return (sign + SYMBOL[currency] + number[len(sign):]) if self.r.random() < 0.5 else SYMBOL[currency] + number
        if style == "code_after":
            return f"{number} {currency}"
        if style == "code_before":
            return f"{currency} {number}"
        return number

    def major(self, minor: int, currency: str) -> Decimal:
        return Decimal(minor) / (10 ** MINOR_DIGITS[currency])

    def noisy(self, value: str) -> str:
        roll = self.r.random()
        if roll < 0.08:
            return f" {value}"
        if roll < 0.16:
            return f"{value} "
        return value

    def random_instant(self, start: datetime, end: datetime) -> datetime:
        span = int((end - start).total_seconds())
        return start + timedelta(seconds=self.r.randrange(span))

    # ---- customers ------------------------------------------------------------

    def add_customer(self, *, email: str, name: str, tz: str | None, status: str,
                     created_raw: str, currency: str) -> int:
        cid = self.next_id("c")
        self.customers.append([cid, name, email, created_raw, tz, status])
        self.cust_meta[cid] = {"tz": (tz or "").strip() or "UTC", "currency": currency,
                               "status": status.strip().lower()}
        return cid

    def random_tz_value(self) -> tuple[str | None, str]:
        """Returns (stored v1 value, effective zone)."""
        roll = self.r.random()
        if roll < 0.05:
            return None, "UTC"
        if roll < 0.08:
            return self.r.choice(["", "  "]), "UTC"
        if self.rare and roll < 0.16:
            tz = self.r.choice(RARE_TIMEZONES)
        else:
            tz = self.r.choice(TIMEZONES)
        return (f" {tz}" if self.r.random() < 0.05 else tz), tz

    def random_status(self) -> str:
        base = self.r.choices(["active", "inactive", "suspended", "deleted"], weights=[75, 12, 6, 7])[0]
        variant = self.r.choice([base, base.capitalize(), base.upper()])
        return self.noisy(variant)

    def random_name(self) -> tuple[str, str, str]:
        first, last = self.r.choice(FIRST), self.r.choice(LAST)
        name = f"{first} {last}"
        roll = self.r.random()
        if roll < 0.08:
            name = f"{first}  {last}"
        elif roll < 0.12:
            name = f"  {first} {last} "
        elif roll < 0.15:
            name = f"{first}\t{last}"
        return first, last, name

    def email_variant(self, email: str) -> str:
        local, domain = email.split("@")
        options = [email.upper(), local.capitalize() + "@" + domain, f" {email}", f"{email} ",
                   local + "@" + domain.upper()]
        return self.r.choice(options)

    def build_customers(self) -> None:
        start = datetime(2021, 1, 1, tzinfo=timezone.utc)
        end = datetime(2024, 6, 30, tzinfo=timezone.utc)
        self.used_emails: set[str] = set()
        base_ids: list[int] = []

        for _ in range(self.n):
            first, last, name = self.random_name()
            while True:
                email = f"{first.lower()}.{last.lower()}{self.r.randrange(1, 999)}@{self.r.choice(DOMAINS)}"
                if email not in self.used_emails:
                    self.used_emails.add(email)
                    break
            stored_tz, tz = self.random_tz_value()
            created = self.fmt_instant(self.random_instant(start, end), tz)
            currency = CURRENCY_FOR_TZ.get(tz, "USD")
            stored_email = self.email_variant(email) if self.r.random() < 0.15 else email
            cid = self.add_customer(email=stored_email, name=name, tz=stored_tz,
                                    status=self.random_status(), created_raw=created, currency=currency)
            base_ids.append(cid)
            self.cust_meta[cid]["email"] = email

        # Forced DST-edge creation timestamps (1.3 + section 3).
        edges = dict(DST_EDGE_TIMES, **(RARE_DST_EDGE_TIMES if self.rare else {}))
        row_of = {c[0]: c for c in self.customers}
        for tz, times in edges.items():
            for t in times:
                cid = self.r.choice(base_ids)
                row = row_of[cid]
                row[4] = tz
                row[3] = t if self.r.random() < 0.5 else t.replace(" ", "T")
                self.cust_meta[cid]["tz"] = tz
                self.cust_meta[cid]["currency"] = CURRENCY_FOR_TZ.get(tz, "USD")

        # Rare: make sure every rare zone has live customers.
        if self.rare:
            for tz in RARE_TIMEZONES:
                for _ in range(2):
                    first, last, name = self.random_name()
                    email = self.fresh_email()
                    cid = self.add_customer(email=email, name=name, tz=tz, status="active",
                                            created_raw=self.fmt_instant(self.random_instant(start, end), tz),
                                            currency=CURRENCY_FOR_TZ.get(tz, "USD"))
                    base_ids.append(cid)
                    self.cust_meta[cid]["email"] = email

        # Random duplicates (1.5): later rows re-using an existing email.
        for cid in self.r.sample(base_ids, max(4, self.n // 15)):
            meta = self.cust_meta[cid]
            stored_tz, tz = self.random_tz_value()
            created = self.fmt_instant(self.random_instant(start, end), tz)
            _, _, name = self.random_name()
            self.add_customer(email=self.email_variant(meta["email"]), name=name, tz=stored_tz,
                              status=self.random_status(), created_raw=created,
                              currency=meta["currency"])

        def nm() -> str:
            return self.random_name()[2]

        # (a) Same instant written two ways -> lowest id must win the tie.
        email = self.fresh_email()
        instant = self.random_instant(start, end).replace(microsecond=0)
        self.add_customer(email=email, name=nm(), tz="America/Chicago", status="active",
                          created_raw=str(int(instant.timestamp())), currency="USD")
        self.add_customer(email=email.upper(), name=nm(), tz="Europe/Berlin", status="active",
                          created_raw=self.fmt_instant(instant, "Europe/Berlin", "space"), currency="USD")
        # (b) Later id created earlier -> later id survives.
        email = self.fresh_email()
        self.add_customer(email=email, name=nm(), tz="UTC", status="Active",
                          created_raw="2023-06-01T10:00:00Z", currency="USD")
        self.add_customer(email=f" {email}", name=nm(), tz="Asia/Tokyo", status="inactive",
                          created_raw="2022-02-02 09:00:00", currency="JPY")
        # (c) Earliest member is deleted -> ignored; survivor inactive but group active.
        email = self.fresh_email()
        self.add_customer(email=email, name=nm(), tz="UTC", status="DELETED",
                          created_raw="2021-03-03 03:03:03", currency="USD")
        self.add_customer(email=email.capitalize(), name=nm(), tz="America/New_York",
                          status="Suspended", created_raw="03/04/2022 08:15", currency="USD")
        self.add_customer(email=email.upper(), name=nm(), tz="America/Los_Angeles",
                          status=" active", created_raw="2023-01-01T00:00:00-08:00", currency="USD")
        # (d) Comparing the raw strings (or ids) picks the wrong survivor: the
        # Sydney row is 2022-07-01T00:00:00Z, one second before the UTC row.
        email = self.fresh_email()
        self.add_customer(email=email, name=nm(), tz=None, status="active",
                          created_raw="2022-07-01 00:00:01", currency="USD")
        self.add_customer(email=email, name=nm(), tz="Australia/Sydney", status="active",
                          created_raw="2022-07-01 10:00:00", currency="USD")
        if self.rare:
            # (e) Fractional seconds are truncated, not rounded: both rows were created at
            # 00:00:01, so the lower id survives (rounding would make the higher id earlier).
            email = self.fresh_email()
            self.add_customer(email=email, name=nm(), tz="UTC", status="active",
                              created_raw="2022-09-09T00:00:01.6Z", currency="USD")
            self.add_customer(email=email, name=nm(), tz="UTC", status="active",
                              created_raw="2022-09-09 00:00:01", currency="USD")
            # (f) 12-hour clock creation times: 12:30 AM is 00:30, 12:10 PM is 12:10.
            for tz, raw in [("America/Chicago", "09/08/2022 12:30 AM"), ("Asia/Kathmandu", "01/15/2023 12:10 PM"),
                            ("Australia/Lord_Howe", "10/01/2023 02:15 am")]:
                self.add_customer(email=self.fresh_email(), name=nm(), tz=tz, status="active",
                                  created_raw=raw, currency="USD")

    def fresh_email(self) -> str:
        while True:
            email = (f"{self.r.choice(FIRST).lower()}.{self.r.choice(LAST).lower()}"
                     f"{self.r.randrange(1, 999)}@{self.r.choice(DOMAINS)}")
            if email not in self.used_emails:
                self.used_emails.add(email)
                return email

    # ---- invoices, lines, payments ---------------------------------------------

    def random_line(self, currency: str) -> tuple[str, str, str | None, Decimal]:
        qty = self.r.choice(["1", "1", "2", "3", "0.5", "1.5", "2.25", "10", " 4"])
        if currency == "JPY":
            price = Decimal(self.r.choice([500, 1200, 3000, 8800, 15000, 120000]))
            if self.r.random() < 0.15:
                price += Decimal("0.5")
            places = 1 if price % 1 else 0
        elif currency in ("KWD", "BHD"):
            mils = self.r.choice([2500, 12750, 45000, 99990, 150000, 333333])
            price = Decimal(mils) / 1000
            places = 3
            if self.r.random() < 0.2:  # sub-fils unit price
                price += Decimal(self.r.choice(["0.0005", "0.0125", "0.0004"]))
                places = 4
        else:
            cents = self.r.choice([999, 1250, 4500, 8000, 12000, 19999, 35000, 150000])
            price = Decimal(cents) / 100
            places = 2
            if self.r.random() < 0.12:  # sub-cent unit price
                price += Decimal(self.r.choice(["0.005", "0.125", "0.375"]))
                places = 3
        disc = self.r.choices([None, "", "0", "10", "12.5", "15", "33.333"],
                              weights=[40, 8, 10, 15, 10, 10, 7])[0]
        price_raw = self.fmt_money(price, currency, places)
        d = Decimal(disc) if disc not in (None, "") else Decimal(0)
        exact = Decimal(qty.strip()) * price * (100 - d) / 100
        return qty, price_raw, disc, exact

    def tax_raw(self, value: str | None) -> tuple[str | None, int]:
        if value is None:
            return self.r.choice([None, None, ""]), 0
        raw = value + ("%" if self.r.random() < 0.4 else "")
        return self.noisy(raw), int(Decimal(value) * 100)

    def add_line(self, inv_id: int, qty: str, price_raw: str, disc: str | None, tax: str | None = None) -> None:
        self.lines.append([self.next_id("l"), inv_id, self.r.choice(SERVICES), qty, price_raw, disc, tax])

    def due_raw_for(self, issued: date) -> str | None:
        roll = self.r.random()
        if roll < 0.06:
            return None
        if roll < 0.09:
            return ""
        if self.rare and roll < 0.17:
            return self.r.choice(["NET 30", "net45", "Net 15", "NET  7", "EOM", "eom ", " Net 60"])
        return self.fmt_date(issued + timedelta(days=self.r.choice([15, 30, 45, 60])))

    def add_refund(self, pay_id: int, amount_minor: int, when: datetime, tz: str, currency: str) -> int:
        rid = self.next_id("r")
        self.refunds.append([rid, pay_id, self.fmt_money(self.major(amount_minor, currency), currency),
                             self.fmt_instant(when, tz)])
        return rid

    def maybe_refunds(self, pay_id: int, prob: float = 0.05) -> None:
        meta = self.pay_meta[pay_id]
        if meta["amount"] <= 1 or self.r.random() >= prob:
            return
        when = meta["instant"] + timedelta(days=self.r.randint(1, 30), minutes=self.r.randrange(1440))
        first = meta["amount"] if self.r.random() < 0.2 else self.r.randint(1, meta["amount"] - 1)
        self.add_refund(pay_id, first, when, meta["tz"], meta["currency"])
        if self.r.random() < 0.3:  # a second refund, which may exceed what is left
            later = when + timedelta(days=self.r.randint(0, 20), minutes=self.r.randrange(1440))
            self.add_refund(pay_id, self.r.randint(1, meta["amount"]), later, meta["tz"], meta["currency"])

    def build_invoices(self) -> None:
        all_cids = [c[0] for c in self.customers]
        pay_start = datetime(2022, 1, 1, tzinfo=timezone.utc)
        dup_candidates: list[list] = []
        self.inv_meta: dict[int, dict] = {}
        forced_half_done = {"USD": False, "JPY": False, "float_trap": False, "KWD": not self.rare}

        def make_invoice(cust_id: int, currency: str, tz: str, *, n_lines: int | None = None,
                         issued: date | None = None, due_raw: str | None | bool = False) -> int:
            iid = self.next_id("i")
            n = iid
            number = self.r.choice([f"INV-{n:06d}", f"inv-{n}", f"#{n}", f"{n}", f"INV {n:06d}", f"INV-{n:06d}"])
            if issued is None:
                issued = date(2022, 1, 1) + timedelta(days=self.r.randrange(0, 900))
            if due_raw is False:
                due_raw = self.due_raw_for(issued)
            status = self.r.choices(["paid", "open", "overdue", "draft", "sent", "void"],
                                    weights=[30, 20, 15, 8, 15, 8])[0]
            status = self.noisy(self.r.choice([status, status.upper(), status.capitalize()]))
            stored_currency = self.r.choice([currency, currency, currency.lower(), f" {currency}"])

            if n_lines is None:
                n_lines = 0 if self.r.random() < 0.03 else self.r.randint(1, 4)
            choices = TAX_CHOICES[currency]
            primary = None if self.r.random() < 0.25 else self.r.choice(choices)
            line_info: list[tuple[int, int]] = []
            for _ in range(n_lines):
                qty, price_raw, disc, exact = self.random_line(currency)
                rate = primary if self.r.random() < 0.75 else self.r.choice(choices + [None])
                tax, bp = self.tax_raw(rate)
                self.add_line(iid, qty, price_raw, disc, tax)
                line_info.append((to_minor(exact, currency), bp))
            # Forced rounding cases (2.4): halves that floats or banker's rounding get wrong.
            if currency == "USD" and not forced_half_done["USD"]:
                self.add_line(iid, "1", "$0.125", None)       # 12.5c -> 13
                self.add_line(iid, "3", "0.105", "")          # 31.5c -> 32
                line_info += [(13, 0), (32, 0)]
                forced_half_done["USD"] = True
            elif currency == "USD" and not forced_half_done["float_trap"]:
                self.add_line(iid, "1", "2.675 USD", None)    # float(2.675)*100 = 267.49999...
                self.add_line(iid, "1", "1.005", "0")         # 100.5c -> 101
                line_info += [(268, 0), (101, 0)]
                forced_half_done["float_trap"] = True
            elif currency == "JPY" and not forced_half_done["JPY"]:
                self.add_line(iid, "1", "¥1,200", "12.5")     # 1050 yen exactly
                self.add_line(iid, "1", "JPY 2.5", None)      # 2.5 yen -> 3
                line_info += [(1050, 0), (3, 0)]
                forced_half_done["JPY"] = True
            elif currency == "KWD" and not forced_half_done["KWD"]:
                self.add_line(iid, "1", "KWD 1.2345", None)   # 1234.5 fils -> 1235
                self.add_line(iid, "3", "0.0005", "")         # 1.5 fils -> 2
                line_info += [(1235, 0), (2, 0)]
                forced_half_done["KWD"] = True

            total_minor = invoice_total(line_info)
            reported = total_minor
            if self.r.random() < 0.05:
                reported += self.r.choice([-100, -1, 1, 50, 1000]) if currency != "JPY" else self.r.choice([-10, 1, 100])
                reported = max(reported, 0)
            self.invoices.append([iid, cust_id, number, stored_currency, self.fmt_date(issued),
                                  due_raw, status, self.fmt_money(self.major(reported, currency), currency)])
            is_void = status.strip().lower() == "void"
            self.inv_meta[iid] = {"cust": cust_id, "currency": currency, "total": total_minor,
                                  "void": is_void, "tz": tz, "issued": issued}

            # Credit notes (2.8), sometimes written as negative amounts.
            credited = 0
            if total_minor > 0 and self.r.random() < 0.08:
                for _ in range(self.r.choice([1, 1, 2])):
                    amt = max(1, total_minor * self.r.randint(5, 40) // 100)
                    credited += amt
                    self.add_credit_note(iid, amt, currency, issued + timedelta(days=self.r.randrange(0, 45)))
            due_amount = max(0, total_minor - credited) if not is_void else total_minor

            # Payments.
            if is_void:
                plan = "partial" if self.r.random() < 0.15 else "none"
            else:
                plan = self.r.choices(["full", "split", "partial", "none", "over"], weights=[45, 15, 15, 20, 5])[0]
            amounts: list[int] = []
            if due_amount > 0:
                if plan == "full":
                    amounts = [due_amount]
                elif plan == "split":
                    first = self.r.randint(1, due_amount)
                    amounts = [first, due_amount - first] if first < due_amount else [first]
                elif plan == "partial":
                    amounts = [max(1, due_amount // self.r.choice([2, 3, 4]))]
                elif plan == "over":
                    amounts = [due_amount + self.r.choice([1, 100])]
            base = datetime.combine(issued, datetime.min.time(), tzinfo=timezone.utc)
            for amt in amounts:
                instant = base + timedelta(days=self.r.randrange(0, 60), seconds=self.r.randrange(86400))
                instant = max(instant, pay_start).replace(second=0)  # lossless in every format
                method = self.r.choice(list(METHOD_SPELLINGS))
                row = self.ref_payment(iid, cust_id, currency, amt, instant, tz,
                                       self.r.choice(METHOD_SPELLINGS[method]))
                dup_candidates.append([row, instant, amt, currency, tz, method])
                self.maybe_refunds(row[0])
            return iid

        self.make_invoice = make_invoice

        for cid in all_cids:
            meta = self.cust_meta[cid]
            for _ in range(self.r.choices([0, 1, 2, 3, 4, 5], weights=[8, 25, 25, 20, 12, 10])[0]):
                make_invoice(cid, meta["currency"], meta["tz"])

        live = [c for c in all_cids if self.cust_meta[c]["status"] != "deleted"]
        usd_cids = [c for c in live if self.cust_meta[c]["currency"] == "USD"]
        jpy_cids = [c for c in live if self.cust_meta[c]["currency"] == "JPY"]
        kwd_cids = [c for c in live if self.cust_meta[c]["currency"] == "KWD"]
        # Make sure every forced rounding case exists.
        while not (forced_half_done["USD"] and forced_half_done["float_trap"]):
            cid = self.r.choice(usd_cids)
            make_invoice(cid, "USD", self.cust_meta[cid]["tz"], n_lines=1)
        if not forced_half_done["JPY"] and jpy_cids:
            cid = self.r.choice(jpy_cids)
            make_invoice(cid, "JPY", self.cust_meta[cid]["tz"], n_lines=1)
        if not forced_half_done["KWD"] and kwd_cids:
            cid = self.r.choice(kwd_cids)
            make_invoice(cid, "KWD", self.cust_meta[cid]["tz"], n_lines=1)

        # Forced: a zero-line invoice (total 0) on a live customer.
        cid = self.r.choice(usd_cids)
        make_invoice(cid, "USD", self.cust_meta[cid]["tz"], n_lines=0)

        # Forced tax rounding (2.5). Two lines of 12.05 at 8.25%: per line 99.41 -> 99 + 99 = 198,
        # per rate group 198.825 -> 199. Two rates on 0.07 each: per group 1.33 -> 1 and 0.49 -> 0
        # (1 in total), once for the whole invoice 1.82 -> 2.
        cid = self.r.choice(usd_cids)
        iid = self.next_id("i")
        self.add_line(iid, "1", "$12.05", None, "8.25%")
        self.add_line(iid, "1", "12.05", "", " 8.25")
        total = invoice_total([(1205, 825), (1205, 825)])
        self.invoices.append([iid, cid, f"INV-{iid:06d}", "USD", "2023-03-03", "2023-04-02", "sent",
                              self.fmt_money(self.major(total, "USD"), "USD")])
        self.inv_meta[iid] = {"cust": cid, "currency": "USD", "total": total, "void": False,
                              "tz": self.cust_meta[cid]["tz"], "issued": date(2023, 3, 3)}
        eur = [c for c in live if self.cust_meta[c]["currency"] == "EUR"]
        cid = self.r.choice(eur)
        iid = self.next_id("i")
        self.add_line(iid, "1", "€0.07", None, "19")
        self.add_line(iid, "1", "0.07 EUR", None, "7%")
        total = invoice_total([(7, 1900), (7, 700)])
        self.invoices.append([iid, cid, f"INV-{iid:06d}", "EUR", "2023-05-05", "2023-06-04", "sent",
                              self.fmt_money(self.major(total, "EUR"), "EUR")])
        self.inv_meta[iid] = {"cust": cid, "currency": "EUR", "total": total, "void": False,
                              "tz": self.cust_meta[cid]["tz"], "issued": date(2023, 5, 5)}

        self.build_forced_allocations()

        # Forced: payments at DST-edge local times (interpreted in the customer's zone).
        edges = dict(DST_EDGE_TIMES, **(RARE_DST_EDGE_TIMES if self.rare else {}))
        for tz, times in edges.items():
            cands = [c for c in live if self.cust_meta[c]["tz"] == tz]
            if not cands:
                continue
            cid = self.r.choice(cands)
            currency = self.cust_meta[cid]["currency"]
            iid = make_invoice(cid, currency, tz, n_lines=1)
            amount = self.fmt_money(Decimal(1 if currency == "JPY" else "0.01") * 100, currency)
            self.raw_ref_payment(iid, cid, currency, amount, self.r.choice(times), "wire")

        # Orphan invoices (2.1): customer ids that never existed.
        max_cid = max(all_cids)
        existing = set(all_cids)
        gaps = [i for i in range(1, max_cid) if i not in existing]
        n_orphans = max(2, self.n // 60)
        orphan_iids = []
        for k in range(n_orphans):
            ghost = gaps[k] if k < len(gaps) and k % 2 == 0 else max_cid + 100050 + k
            orphan_iids.append(make_invoice(ghost, "USD", "UTC"))
        # A credit note on an invoice that exists but is not migrated: dropped silently.
        self.add_credit_note(orphan_iids[0], 500, "USD", date(2023, 2, 2))

        # Duplicate payments (2.6): same instant/amount, often written differently, later id.
        self.r.shuffle(dup_candidates)
        n_dups = max(4, len(dup_candidates) // 30)
        dup_rows = []
        for row, instant, amt, currency, tz, method in dup_candidates[:n_dups]:
            style = self.r.choice(["epoch", "z", "space", "us", "t"] + (["frac_z", "ampm"] if self.rare else []))
            dup_ts = self.fmt_instant(instant, tz, style)
            dup = self.raw_ref_payment(row[1], None, currency, self.fmt_money(self.major(amt, currency), currency),
                                       dup_ts, self.r.choice(METHOD_SPELLINGS[self.r.choice([method, "card"])]))
            self.pay_meta[dup[0]] = {"amount": amt, "instant": instant, "tz": tz, "currency": currency}
            dup_rows.append((dup[0], row[0]))
            self.dup_ids.add(dup[0])
        # A near-duplicate that is NOT a duplicate (different amount, same instant).
        row, instant, amt, currency, tz, _ = dup_candidates[n_dups]
        self.raw_ref_payment(row[1], None, currency, self.fmt_money(self.major(amt + 1, currency), currency),
                             self.fmt_instant(instant, tz, "z"), "ach")
        if self.rare:
            # Refunds of dropped duplicates move to the kept payment (2.7); the second one then
            # exceeds what the kept payment can still refund.
            for dup_id, kept_id in dup_rows[:3]:
                meta = self.pay_meta[kept_id]
                when = meta["instant"] + timedelta(days=5, minutes=17)
                part = max(1, meta["amount"] // 3)
                self.add_refund(dup_id, part, when, meta["tz"], meta["currency"])
                self.add_refund(kept_id, meta["amount"] - part + 1, when + timedelta(days=1), meta["tz"],
                                meta["currency"])
            # A duplicate whose only difference is a fractional second (truncated, so a duplicate).
            row, instant, amt, currency, tz, _ = dup_candidates[n_dups + 1]
            self.raw_ref_payment(row[1], None, currency, self.fmt_money(self.major(amt, currency), currency),
                                 instant.strftime("%Y-%m-%dT%H:%M:%S") + ".75Z", "card")

        # Orphan lines and payments: invoice ids that never existed.
        existing_inv = {i[0] for i in self.invoices}
        max_iid = max(existing_inv)
        inv_gaps = [i for i in range(1, max_iid) if i not in existing_inv]
        for k in range(max(2, self.n // 80)):
            ghost = inv_gaps[k] if k < len(inv_gaps) and k % 2 == 0 else max_iid + 100020 + k
            qty, price_raw, disc, _ = self.random_line("USD")
            self.add_line(ghost, qty, price_raw, disc)
        orphan_pays = []
        for k in range(max(2, self.n // 80)):
            ghost = inv_gaps[-1 - k] if k < len(inv_gaps) and k % 2 == 0 else max_iid + 100040 + k
            orphan_pays.append(self.raw_ref_payment(ghost, None, "USD", "$25.00", "2023-05-05T12:00:00Z",
                                                    self.r.choice(METHOD_SPELLINGS["card"])))
        # Orphan credit notes (2.8).
        for k in range(2):
            self.credit_notes.append([self.next_id("n"), max_iid + 100070 + k, "-$10.00", "2023-03-03"])
        # A refund of a payment that exists but is not migrated (orphan): dropped silently.
        self.refunds.append([self.next_id("r"), orphan_pays[0][0], "$5.00", "2023-05-06T12:00:00Z"])

        self.build_unreferenced_payments(all_cids)

    def add_credit_note(self, iid: int, amount_minor: int, currency: str, issued: date) -> None:
        sign = -1 if self.r.random() < 0.5 else 1
        self.credit_notes.append([self.next_id("n"), iid,
                                  self.fmt_money(sign * self.major(amount_minor, currency), currency),
                                  self.fmt_date(issued)])

    def raw_ref_payment(self, iid: int, cust_id: int | None, currency: str, amount: str, ts: str,
                        method: str) -> list:
        """Append a referenced payment. Its customer_id/currency columns are ignored by the
        spec (2.6), so they are usually NULL but sometimes stale or simply wrong."""
        roll = self.r.random()
        hint_cust = None
        if roll < 0.15 and cust_id is not None:
            hint_cust = cust_id
        elif roll < 0.22:
            hint_cust = self.r.choice(self.customers)[0]
        hint_cur = None
        if self.r.random() < 0.15:
            hint_cur = self.r.choice(["USD", "EUR", "gbp", currency])
        row = [self.next_id("p"), iid, hint_cust, hint_cur, amount, ts, method]
        self.payments.append(row)
        return row

    def ref_payment(self, iid: int, cust_id: int, currency: str, amount_minor: int, instant: datetime,
                    tz: str, method: str) -> list:
        row = self.raw_ref_payment(iid, cust_id, currency, self.fmt_money(self.major(amount_minor, currency), currency),
                                   self.fmt_instant(instant, tz), method)
        self.pay_meta[row[0]] = {"amount": amount_minor, "instant": instant, "tz": tz, "currency": currency}
        return row

    def unref_payment(self, cust_id: int, currency: str, amount_minor: int, instant: datetime, tz: str,
                      style: str | None = None) -> list:
        stored_cur = self.r.choice([currency, currency, currency.lower(), f"{currency} "])
        ref = self.r.choice([None, None, None, ""])
        method = self.r.choice(METHOD_SPELLINGS[self.r.choice(["ach", "ach", "wire", "check"])])
        row = [self.next_id("p"), ref, cust_id, stored_cur, self.fmt_money(self.major(amount_minor, currency), currency),
               self.fmt_instant(instant, tz, style), method]
        self.payments.append(row)
        self.pay_meta[row[0]] = {"amount": amount_minor, "instant": instant, "tz": tz, "currency": currency}
        return row

    # ---- forced allocation scenarios (2.9) --------------------------------------

    def forced_customer(self, tz: str, invoice_specs, payment_specs, credit_specs=(), refund_specs=()) -> None:
        """A fresh customer with hand-picked invoices (issued, due, total_minor), payments
        (invoice index or None, amount_minor, instant), credit notes (invoice index, amount_minor)
        and refunds (payment index, amount_minor, instant). Random data never touches it."""
        first, last, name = self.random_name()
        email = self.fresh_email()
        currency = CURRENCY_FOR_TZ.get(tz, "USD")
        cid = self.add_customer(email=email, name=name, tz=tz, status="active",
                                created_raw="2022-11-20 09:30:00", currency=currency)
        self.forced_cids.add(cid)
        iids = []
        for issued, due, total in invoice_specs:
            iid = self.next_id("i")
            iids.append(iid)
            price = self.fmt_money(self.major(total, currency), currency)
            self.add_line(iid, "1", price, None)
            self.invoices.append([iid, cid, f"INV-{iid:06d}", currency, self.fmt_date(issued),
                                  self.fmt_date(due), "sent", price])
            self.inv_meta[iid] = {"cust": cid, "currency": currency, "total": total,
                                  "void": False, "tz": tz, "issued": issued}
        for inv_index, amount in credit_specs:
            self.add_credit_note(iids[inv_index], amount, currency, invoice_specs[inv_index][0])
        pids = []
        for inv_index, amount, instant in payment_specs:  # list order = id order
            if inv_index is None:
                row = self.unref_payment(cid, currency, amount, instant, tz)
            else:
                row = self.ref_payment(iids[inv_index], None, currency, amount, instant, tz, "card")
            pids.append(row[0])
        for pay_index, amount, instant in refund_specs:
            self.add_refund(pids[pay_index], amount, instant, tz, currency)

    def build_forced_allocations(self) -> None:
        """Each engine rule is pinned down by three customers (different zones, currencies and
        dates), so the snapshot shows every rule several times outside the hand edits."""
        def at(d: date, h: int, m: int = 0) -> datetime:
            return datetime(d.year, d.month, d.day, h, m, tzinfo=timezone.utc)

        D = date
        for k, tz in enumerate(["America/Chicago", "Europe/Berlin", "Asia/Tokyo"]):
            s = timedelta(days=130 * k)
            # E1 Credit pays the earliest-due invoice first, not the earliest-issued one.
            self.forced_customer(tz, [(D(2023, 1, 10) + s, D(2023, 3, 11) + s, 30000),
                                      (D(2023, 2, 1) + s, D(2023, 2, 16) + s, 20000),
                                      (D(2023, 1, 17) + s, D(2023, 2, 20) + s, 12000)],
                                 [(None, 25000, at(D(2023, 3, 1) + s, 15))])
            # E2 Invoices due the same day share a payment in proportion to what is open on them;
            #    the spare minor unit goes to the largest remainder (the middle id here).
            self.forced_customer(tz, [(D(2023, 5, 1) + s, D(2023, 5, 31) + s, 70000),
                                      (D(2023, 5, 1) + s, D(2023, 5, 31) + s, 100000),
                                      (D(2023, 5, 1) + s, D(2023, 5, 31) + s, 80000)],
                                 [(None, 100001, at(D(2023, 6, 15) + s, 11))])
            # E3 ...largest remainder, not largest balance (the smaller, higher-id invoice wins).
            self.forced_customer(tz, [(D(2023, 4, 3) + s, D(2023, 4, 30) + s, 10000),
                                      (D(2023, 4, 6) + s, D(2023, 4, 30) + s, 6000)],
                                 [(None, 4701, at(D(2023, 5, 9) + s, 10))])
            # E4 Equal remainders: lower invoice id wins (the higher id was issued earlier).
            self.forced_customer(tz, [(D(2023, 3, 5) + s, D(2023, 3, 31) + s, 10000),
                                      (D(2023, 3, 1) + s, D(2023, 3, 31) + s, 10000)],
                                 [(None, 10001, at(D(2023, 4, 12) + s, 9))])
            # E5 Shares follow what is still open (after a referenced payment), not the totals.
            self.forced_customer(tz, [(D(2023, 3, 1) + s, D(2023, 3, 31) + s, 10000),
                                      (D(2023, 3, 2) + s, D(2023, 3, 31) + s, 10000)],
                                 [(0, 6000, at(D(2023, 3, 10) + s, 12)),
                                  (None, 7000, at(D(2023, 3, 20) + s, 12))])
            # E6 A group the payment can cover is paid in full before the next due date gets any.
            self.forced_customer(tz, [(D(2023, 5, 2) + s, D(2023, 5, 31) + s, 3000),
                                      (D(2023, 5, 3) + s, D(2023, 5, 31) + s, 2000),
                                      (D(2023, 5, 1) + s, D(2023, 6, 30) + s, 10000)],
                                 [(None, 8000, at(D(2023, 6, 5) + s, 14))])
            # E7 Referenced payments in time order, not id order (the lower-id payment is later and
            #    carries the excess); a time tie between an unreferenced payment and a referenced
            #    payment's excess is broken by payment id (the unreferenced one is lower).
            tie = at(D(2023, 7, 15) + s, 10)
            self.forced_customer(tz, [(D(2023, 6, 1) + s, D(2023, 6, 30) + s, 10000),
                                      (D(2023, 6, 5) + s, D(2023, 7, 5) + s, 5000),
                                      (D(2023, 7, 1) + s, D(2023, 7, 31) + s, 4000),
                                      (D(2023, 7, 2) + s, D(2023, 8, 1) + s, 2000)],
                                 [(0, 7000, at(D(2023, 6, 20) + s, 12)),
                                  (0, 6000, at(D(2023, 6, 10) + s, 9)),
                                  (None, 2500, tie),
                                  (2, 7000, tie)])
            # E10 Leftover credit goes to later invoices only after every source has paid the
            #     invoices issued by its own date.
            self.forced_customer(tz, [(D(2023, 1, 1) + s, D(2023, 3, 1) + s, 5000),
                                      (D(2023, 1, 15) + s, D(2023, 1, 31) + s, 10000)],
                                 [(None, 8000, at(D(2023, 1, 10) + s, 12)),
                                  (None, 10000, at(D(2023, 1, 20) + s, 12))])
            # E11 The second pass uses the same due order (the earlier-issued, lower-id invoice is
            #     due later); the transfer predates both invoices.
            self.forced_customer(tz, [(D(2023, 9, 1) + s, D(2023, 11, 30) + s, 10000),
                                      (D(2023, 9, 10) + s, D(2023, 9, 25) + s, 9000)],
                                 [(None, 10000, at(D(2023, 8, 20) + s, 12))])
            # E12 Refunds come off the payment first (unreferenced and referenced).
            self.forced_customer(tz, [(D(2023, 2, 1) + s, D(2023, 3, 1) + s, 10000),
                                      (D(2023, 2, 2) + s, D(2023, 3, 2) + s, 5000)],
                                 [(None, 10000, at(D(2023, 2, 10) + s, 12)),
                                  (1, 5000, at(D(2023, 2, 11) + s, 12))],
                                 refund_specs=[(0, 4000, at(D(2023, 3, 20) + s, 8)),
                                               (1, 1000, at(D(2023, 3, 21) + s, 8))])
            # E13 Credit notes reduce what an invoice can take; the rest of the payment is excess.
            self.forced_customer(tz, [(D(2023, 8, 1) + s, D(2023, 8, 31) + s, 10000)],
                                 [(0, 10000, at(D(2023, 8, 10) + s, 12))],
                                 credit_specs=[(0, 3000)])

        # E8 Credit only pays invoices already issued on the payment's LOCAL date: 03:00Z on
        #    Mar 1 is still Feb 28 in US zones, so the later-issued, earlier-due invoice only gets
        #    what is left in the second pass.
        for tz in ["America/Chicago", "America/New_York", "America/Los_Angeles"]:
            self.forced_customer(tz, [(D(2023, 2, 1), D(2023, 4, 1), 10000),
                                      (D(2023, 3, 1), D(2023, 3, 15), 10000)],
                                 [(None, 12000, at(D(2023, 3, 1), 3))])
        # E9 An invoice issued ON the payment's local date is eligible: these instants are already
        #    May 10 locally (still May 9 in UTC).
        for tz, instant in [("Asia/Tokyo", at(D(2023, 5, 9), 16)), ("Australia/Sydney", at(D(2023, 5, 9), 15)),
                            ("Europe/Berlin", at(D(2023, 5, 9), 22, 30))]:
            self.forced_customer(tz, [(D(2023, 5, 1), D(2023, 7, 1), 10000),
                                      (D(2023, 5, 10), D(2023, 5, 20), 10000)],
                                 [(None, 10000, instant)])

    # ---- unreferenced payments, refunds, credit notes, rates ---------------------

    def build_unreferenced_payments(self, all_cids: list[int]) -> None:
        """Bank transfers without remittance info (2.6/2.9), plus their edge cases."""
        start = datetime(2022, 3, 1, tzinfo=timezone.utc)
        end = datetime(2024, 12, 31, tzinfo=timezone.utc)
        invoices_of: dict[int, list[dict]] = {}
        for meta in self.inv_meta.values():
            invoices_of.setdefault(meta["cust"], []).append(meta)
        live = [c for c in all_cids if self.cust_meta[c]["status"] != "deleted"]

        def when() -> datetime:
            return self.random_instant(start, end).replace(second=0)

        def amount_for(cid: int, currency: str) -> int:
            mine = [m for m in invoices_of.get(cid, []) if m["currency"] == currency and m["total"] > 0]
            if mine and self.r.random() < 0.6:
                inv = self.r.choice(mine)
                return inv["total"] if self.r.random() < 0.7 else max(1, inv["total"] // 2)
            scale = 10 ** MINOR_DIGITS[currency]
            return self.r.randint(10, 3000) * scale + (self.r.choice([0, 0, 50, 99]) if scale > 1 else 0)

        unref_rows = []
        for cid in self.r.sample(all_cids, max(10, len(all_cids) // 4)):
            meta = self.cust_meta[cid]
            for _ in range(self.r.choice([1, 1, 2])):
                currency = meta["currency"]
                if self.r.random() < 0.1:
                    currency = self.r.choice([c for c in ("USD", "EUR", "GBP", "JPY") if c != currency])
                instant = when()
                amount_minor = amount_for(cid, currency)
                row = self.unref_payment(cid, currency, amount_minor, instant, meta["tz"])
                unref_rows.append((amount_minor, cid, currency, instant))
                self.maybe_refunds(row[0])

        # Webhook duplicates of unreferenced payments (same customer, currency, amount, instant).
        for amount_minor, cid, currency, instant in self.r.sample(unref_rows, max(3, len(unref_rows) // 15)):
            self.unref_payment(cid, currency, amount_minor, instant, self.cust_meta[cid]["tz"],
                               self.r.choice(["epoch", "z", "offset"]))

        # Forced: the same transfer recorded under two merged duplicate customers -> duplicate (2.6),
        # because both belong to the same v2 customer.
        groups: dict[str, list[int]] = {}
        for c in self.customers:
            if (c[5] or "").strip().lower() != "deleted":
                groups.setdefault((c[2] or "").strip().lower(), []).append(c[0])
        multi = [ids for ids in groups.values() if len(ids) >= 2 and not (set(ids) & self.forced_cids)]
        for ids in self.r.sample(multi, min(3, len(multi))):
            a, b = ids[0], ids[1]
            currency = self.cust_meta[a]["currency"]
            instant = when()
            amount_minor = amount_for(a, currency)
            self.unref_payment(a, currency, amount_minor, instant, self.cust_meta[a]["tz"])
            self.unref_payment(b, currency, amount_minor, instant, self.cust_meta[b]["tz"], "z")

        # Forced: a full referenced payment on a void invoice -> all of it is excess credit.
        voids = [(iid, m) for iid, m in self.inv_meta.items() if m["void"] and m["total"] > 0
                 and m["cust"] in self.cust_meta and self.cust_meta[m["cust"]]["status"] != "deleted"]
        for iid, m in self.r.sample(voids, min(2, len(voids))):
            base = datetime.combine(m["issued"], datetime.min.time(), tzinfo=timezone.utc)
            self.ref_payment(iid, m["cust"], m["currency"], m["total"], base + timedelta(days=3, hours=10), m["tz"], "card")
        # Forced: credit notes on void invoices are not migrated (2.8).
        for iid, m in self.r.sample(voids, min(2, len(voids))):
            self.add_credit_note(iid, max(1, m["total"] // 4), m["currency"], m["issued"] + timedelta(days=2))
        # Forced: credit notes adding up to more than the invoice (one written negative).
        opens = [(iid, m) for iid, m in self.inv_meta.items() if not m["void"] and m["total"] > 100
                 and m["cust"] in self.cust_meta and self.cust_meta[m["cust"]]["status"] != "deleted"
                 and m["cust"] not in self.forced_cids]
        for iid, m in self.r.sample(opens, 3):
            self.credit_notes.append([self.next_id("n"), iid,
                                      "-" + self.fmt_money(self.major(m["total"] // 2 + 1, m["currency"]), m["currency"], european=False),
                                      self.fmt_date(m["issued"] + timedelta(days=9))])
            self.add_credit_note(iid, m["total"] // 2 + 7, m["currency"], m["issued"] + timedelta(days=11))
        # Forced: a credit note on a deleted customer's invoice (dropped silently).
        dead = [iid for iid, m in self.inv_meta.items() if m["cust"] in self.cust_meta
                and self.cust_meta[m["cust"]]["status"] == "deleted"]
        if dead:
            self.add_credit_note(self.r.choice(dead), 300, self.inv_meta[dead[0]]["currency"], date(2023, 1, 9))

        # Forced refunds (2.7): orphan refunds; a refund of a deleted customer's payment (silent);
        # a later-id refund that comes first in time, so it is the earlier one that exceeds.
        existing_pays = {p[0] for p in self.payments}
        ghost = max(existing_pays) + 100011
        for k in range(2):
            self.refunds.append([self.next_id("r"), ghost + 3 * k, "$9.99", "2023-08-08 08:08:08"])
        pays_by_id = {p[0]: p for p in self.payments}
        dead_pays = [pid for pid, p in pays_by_id.items() if p[1] in self.inv_meta
                     and self.inv_meta[p[1]]["cust"] in self.cust_meta
                     and self.cust_meta[self.inv_meta[p[1]]["cust"]]["status"] == "deleted"]
        if dead_pays:
            pid = self.r.choice(dead_pays)
            self.refunds.append([self.next_id("r"), pid, "1.00", "2023-09-09T09:09:00Z"])
        refunded = {r[1] for r in self.refunds}
        cand = [pid for pid, m in self.pay_meta.items() if m["amount"] >= 100 and pid in pays_by_id
                and pid not in refunded and pid not in self.dup_ids
                and pays_by_id[pid][1] in self.inv_meta and not self.inv_meta[pays_by_id[pid][1]]["void"]
                and self.inv_meta[pays_by_id[pid][1]]["cust"] not in self.forced_cids
                and self.cust_meta.get(self.inv_meta[pays_by_id[pid][1]]["cust"], {}).get("status") != "deleted"]
        picked = self.r.sample(cand, 4)
        for pid in picked[:2]:
            m = self.pay_meta[pid]
            t = m["instant"] + timedelta(days=4)
            a = m["amount"] * 7 // 10
            b = m["amount"] * 6 // 10
            self.add_refund(pid, a, t + timedelta(hours=5), m["tz"], m["currency"])  # lower id, later
            self.add_refund(pid, b, t, m["tz"], m["currency"])                       # higher id, earlier
        # ...and after a refund that exceeds, a later smaller one still fits.
        for pid in picked[2:]:
            m = self.pay_meta[pid]
            t = m["instant"] + timedelta(days=6)
            for k, share in enumerate((5, 6, 3)):
                self.add_refund(pid, m["amount"] * share // 10, t + timedelta(hours=k), m["tz"], m["currency"])

        # Orphans: unreferenced payments for customers that never existed.
        existing = {c[0] for c in self.customers}
        ghost = max(existing) + 7
        for k in range(max(2, self.n // 100)):
            while ghost in existing:
                ghost += 1
            row = [self.next_id("p"), None, ghost, "USD", "$" + str(self.r.randint(20, 500)) + ".00",
                   self.fmt_instant(when(), "UTC", "z"), "ach"]
            self.payments.append(row)
            ghost += 3

        if self.rare:
            self.build_rare_cases(live)

    def build_rare_cases(self, live: list[int]) -> None:
        """Situations the spec describes that the snapshot never shows (only with --rare)."""
        usd = [c for c in live if self.cust_meta[c]["currency"] == "USD" and c not in self.forced_cids]
        eur = [c for c in live if self.cust_meta[c]["currency"] == "EUR" and c not in self.forced_cids]
        cid = self.r.choice(usd)
        tz = self.cust_meta[cid]["tz"]
        # Payment terms (2.2), including EOM in a leap February.
        for issued, term in [(date(2024, 2, 10), "EOM"), (date(2023, 2, 10), " eom"),
                             (date(2023, 1, 31), "NET 30"), (date(2023, 12, 20), "net15")]:
            self.make_invoice(cid, "USD", tz, n_lines=1, issued=issued, due_raw=term)
        # 12-hour clock around midnight and noon, fractional seconds >= .5, offset without colon.
        iid = self.make_invoice(cid, "USD", tz, n_lines=2, issued=date(2023, 6, 1), due_raw="")
        for ts in ["06/03/2023 12:05 AM", "06/04/2023 12:40 PM", "06/05/2023 11:59 pm"]:
            self.raw_ref_payment(iid, None, None, "$1.00", ts, "card")
        self.raw_ref_payment(iid, None, None, "$1.50", "2023-06-07T23:59:59.999Z", "card")
        self.raw_ref_payment(iid, None, None, "$2.50", "2023-06-08 08:00:00.5", "wire")
        self.raw_ref_payment(iid, None, None, "$3.50", "2023-06-09T08:00:00+0530", "wire")
        self.raw_ref_payment(iid, None, None, "$4.50", "2023-06-09T08:00:00-0330", "wire")
        # European notation (4), including a single decimal digit and a negative credit note.
        cid = self.r.choice(eur)
        tz = self.cust_meta[cid]["tz"]
        iid = self.next_id("i")
        self.add_line(iid, "1", "1.234,50 €", None, "19")
        self.add_line(iid, "2", "12,5", None, "19%")
        self.invoices.append([iid, cid, f"INV-{iid:06d}", "EUR", "2023-07-07", "NET 14", "sent", "EUR 1.498,81"])
        self.inv_meta[iid] = {"cust": cid, "currency": "EUR", "total": 149881, "void": False, "tz": tz,
                              "issued": date(2023, 7, 7)}
        self.raw_ref_payment(iid, None, None, "€1.000,00", "2023-07-20 10:00:00", "wire")
        self.raw_ref_payment(iid, None, None, "1,000.00 EUR", "2023-07-21 10:00:00", "wire")
        self.credit_notes.append([self.next_id("n"), iid, "-12,5 EUR", "2023-07-08"])
        # European notation with three decimals: only the "." before the last "," shows it.
        kwd = [c for c in live if self.cust_meta[c]["currency"] == "KWD"]
        if kwd:
            cid = self.r.choice(kwd)
            self.payments.append([self.next_id("p"), None, cid, "KWD", "1.234,567 KWD",
                                  "2023-11-11 11:11:00", "wire"])
        # 3-decimal currencies: a BHD invoice before BHD rates start (missing_fx_rate, 2.11).
        bhd = [c for c in live if self.cust_meta[c]["currency"] == "BHD"]
        if bhd:
            cid = self.r.choice(bhd)
            iid = self.make_invoice(cid, "BHD", self.cust_meta[cid]["tz"], n_lines=2, issued=date(2022, 3, 3))

    def build_fx_rates(self) -> None:
        """Daily weekday rates with gaps and a few later corrections (2.11). With --rare, the
        3-decimal currencies too, and BHD only from mid-2023 (missing rates before)."""
        currencies = ["EUR", "GBP", "JPY"] + (["KWD", "BHD"] if self.rare else [])
        rows = []
        for cur in currencies:
            rate = FX_START[cur]
            d = date(2021, 12, 1) if cur != "BHD" else date(2023, 6, 1)
            while d <= date(2025, 1, 31):
                if d.weekday() < 5 and self.r.random() > 0.02:
                    rate = rate * (1 + Decimal(self.r.randint(-60, 60)) / 10000)
                    q = Decimal(1).scaleb(-FX_PLACES[cur])
                    rows.append([cur, d, rate.quantize(q)])
                d += timedelta(days=1)
        for cur, d, rate in rows:
            self.fx.append([self.next_id("x"), self.noisy(self.r.choice([cur, cur, cur.lower()])),
                            self.fmt_date(d), self.noisy(str(rate))])
        # Corrections: a second row for the same currency and date, with a higher id.
        for cur, d, rate in self.r.sample(rows, max(5, len(rows) // 100)):
            fixed = (rate * Decimal("1.01")).quantize(Decimal(1).scaleb(-FX_PLACES[cur]))
            self.fx.append([self.next_id("x"), cur, self.fmt_date(d), str(fixed)])

    def write(self, path: str) -> None:
        db = sqlite3.connect(path)
        db.executescript(V1_SCHEMA)
        with db:
            db.executemany("INSERT INTO customers VALUES (?, ?, ?, ?, ?, ?)", self.customers)
            db.executemany("INSERT INTO invoices VALUES (?, ?, ?, ?, ?, ?, ?, ?)", self.invoices)
            db.executemany("INSERT INTO invoice_lines VALUES (?, ?, ?, ?, ?, ?, ?)", self.lines)
            db.executemany("INSERT INTO payments VALUES (?, ?, ?, ?, ?, ?, ?)", self.payments)
            db.executemany("INSERT INTO refunds VALUES (?, ?, ?, ?)", self.refunds)
            db.executemany("INSERT INTO credit_notes VALUES (?, ?, ?, ?)", self.credit_notes)
            db.executemany("INSERT INTO fx_rates VALUES (?, ?, ?, ?)", self.fx)
        db.close()


def generate(path: str, seed: int, n_customers: int, rare: bool = False) -> Gen:
    g = Gen(seed, n_customers, rare)
    g.build_customers()
    g.build_invoices()
    g.build_fx_rates()
    g.write(path)
    return g


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out")
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--customers", type=int, default=300)
    parser.add_argument("--rare", action="store_true", help="also generate the situations the snapshot lacks")
    args = parser.parse_args()
    generate(args.out, args.seed, args.customers, args.rare)


if __name__ == "__main__":
    main()
