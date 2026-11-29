"""Generate one month of ledger/bank data for the bank-reconciliation task.

Not part of the agent's environment and not used at grading time: it was run once to
produce environment/app/sample/ and tests/hidden/*/ (see tools/README.md).

Every scenario records the matches it *intends*; after writing the files the script runs
the reference solution (solution/reconcile.py, which implements RULES.md and nothing
else) and asserts that its output equals the intended matches. A disagreement means the
data exercises a case the rules do not pin down, so the month is rejected.
"""

from __future__ import annotations

import argparse
import bisect
import csv
import itertools
import json
import random
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
CENT = Decimal("0.01")
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

US_HOLIDAYS = {  # Federal Reserve holidays
    2025: ["2025-01-01", "2025-01-20", "2025-02-17", "2025-05-26", "2025-06-19", "2025-07-04",
           "2025-09-01", "2025-10-13", "2025-11-11", "2025-11-27", "2025-12-25"],
    2026: ["2026-01-01", "2026-01-19", "2026-02-16", "2026-05-25", "2026-06-19", "2026-07-03",
           "2026-09-07", "2026-10-12", "2026-11-11", "2026-11-26", "2026-12-25"],
}

VENDORS = ["Acme Office Supply", "Northwind Logistics", "Contoso Cloud", "Globex Utilities",
           "Initech Consulting", "Umbrella Insurance", "Stark Hardware", "Wayne Facilities",
           "Hooli Ads", "Pied Piper Hosting", "Vandelay Imports", "Soylent Catering",
           "Wonka Events", "Tyrell Staffing", "Cyberdyne Security", "Gringotts Payroll Svc"]
CUSTOMERS = ["Blue Sky Retail", "Oceanic Airlines", "Monarch Foods", "Prestige Worldwide",
             "Dunder Supply Co", "Bluth Company", "Massive Dynamic", "Sterling Cooper"]
EU_VENDORS = ["Kaufhaus Berlin GmbH", "Lumiere SARL", "Rossi Design SRL", "Nordlicht AB"]


class CentSet:
    """Sorted multiset of cent amounts with fast neighbourhood queries."""

    def __init__(self):
        self.xs: list[int] = []

    def add(self, c: int) -> None:
        bisect.insort(self.xs, c)

    def any_within(self, lo: int, hi: int) -> bool:
        i = bisect.bisect_left(self.xs, lo)
        return i < len(self.xs) and self.xs[i] <= hi


class BandSet:
    """Disjoint closed intervals of cents."""

    def __init__(self):
        self.los: list[int] = []
        self.his: list[int] = []

    def free(self, lo: int, hi: int, gap: int) -> bool:
        i = bisect.bisect_left(self.los, lo)
        if i < len(self.los) and self.los[i] <= hi + gap:
            return False
        return not (i > 0 and self.his[i - 1] >= lo - gap)

    def add(self, lo: int, hi: int) -> None:
        i = bisect.bisect_left(self.los, lo)
        self.los.insert(i, lo)
        self.his.insert(i, hi)


class Month:
    def __init__(self, year: int, month: int, seed: int, scale: int = 1):
        self.rng = random.Random(seed)
        self.year, self.month = year, month
        self.first = date(year, month, 1)
        nxt = date(year + (month == 12), month % 12 + 1, 1)
        self.last = nxt - timedelta(days=1)
        self.holidays = sorted({date.fromisoformat(d) for y in (year, year + 1)
                                for d in US_HOLIDAYS.get(y, [])})
        self.ledger: list[dict] = []
        self.bank: list[dict] = []
        self.intended: dict[str, list[str]] = {}
        self.scale = scale
        # Every amount is at least min_gap cents (in absolute value) from every other unless
        # a scenario deliberately reuses it; small months keep them $1 apart for readability.
        self.min_gap = 100 if scale == 1 else 2
        self.eur_hi = 1 if scale == 1 else max(1, scale // 2)  # widen EUR amounts in big months
        self.used_cents = CentSet()
        self.wire_bands = BandSet()  # USD cent ranges used by EUR entries / wires
        self.taken_ids: set[str] = set()
        self.ledger_ids = iter(self.rng.sample(range(1, 1000000), 400 * scale))
        self.bank_ids = iter(self.rng.sample(range(100000, 1000000), 600 * scale))
        self.refs = iter(self.rng.sample(range(10000, 100000), 100 * scale))
        # EUR/USD drifts by up to ~0.4% a day so using the wrong day's rate is visible.
        self.rates, r = {}, Decimal("1.0800") + Decimal(self.rng.randint(-300, 300)) / 10000
        d = self.first - timedelta(days=10)
        while d <= self.last + timedelta(days=20):
            r = (r * (1 + Decimal(self.rng.uniform(-0.004, 0.004)))).quantize(Decimal("0.0001"))
            self.rates[d] = r
            d += timedelta(days=1)

    # --- calendar helpers -------------------------------------------------------------
    def is_bd(self, d: date) -> bool:
        return d.weekday() < 5 and d not in self.holidays

    def add_bd(self, d: date, k: int) -> date:
        """The k-th business day after d (k >= 1); k == 0 returns d itself."""
        while k:
            d += timedelta(days=1)
            k -= self.is_bd(d)
        return d

    def sub_bd(self, d: date, k: int) -> date:
        while k:
            d -= timedelta(days=1)
            k -= self.is_bd(d)
        return d

    def rand_day(self, lo: int = 1, hi_from_end: int = 7) -> date:
        return self.first + timedelta(days=self.rng.randint(lo - 1, (self.last - self.first).days - hi_from_end))

    def lag(self, d: date, lo: int = 0, hi: int = 3) -> date:
        k = self.rng.randint(lo, hi)
        if k == 0 and not self.is_bd(d):
            k = 1  # the bank only posts on business days
        return self.add_bd(d, k)

    # --- amounts ----------------------------------------------------------------------
    def fresh_amount(self, lo: float, hi: float) -> Decimal:
        """A new amount at least min_gap cents away (in absolute value) from every amount used so far."""
        g = self.min_gap
        while True:
            c = self.rng.randint(int(lo * 100), int(hi * 100))
            if not self.used_cents.any_within(c - g + 1, c + g - 1):
                self.used_cents.add(c)
                return Decimal(c) / 100

    def reserve(self, amt: Decimal) -> None:
        self.used_cents.add(int(abs(amt) * 100))

    def is_free(self, amt: Decimal) -> bool:
        c, g = int(abs(amt) * 100), self.min_gap
        return not self.used_cents.any_within(c - g + 1, c + g - 1)

    def eur_to_usd(self, eur: Decimal, d: date) -> Decimal:
        return (eur * self.rates[d]).quantize(CENT, rounding=ROUND_HALF_UP)

    # --- formatting -------------------------------------------------------------------
    def fmt_amount(self, a: Decimal) -> str:
        neg, s = a < 0, f"{abs(a):.2f}"
        if self.rng.random() < 0.6:
            whole, frac = s.split(".")
            s = f"{int(whole):,}.{frac}"
        if self.rng.random() < 0.4:
            s = "$" + s
        style = self.rng.choice(["sign", "sign", "paren", "crdr"])
        if style == "crdr":
            return f"{s} {'DR' if neg else 'CR'}"
        if neg:
            return f"({s})" if style == "paren" else f"-{s}"
        return s

    def fmt_date(self, d: date) -> str:
        style = self.rng.choice(["iso", "us", "mon"])
        if style == "iso":
            return d.isoformat()
        if style == "us":
            return d.strftime("%m/%d/%Y")
        return f"{d.day:02d}-{MON[d.month - 1]}-{d.year}"

    # --- record builders --------------------------------------------------------------
    def L(self, d: date, payee: str, amount: Decimal, currency: str = "USD", memo: str = "") -> str:
        eid = f"L-{next(self.ledger_ids):06d}"
        while eid in self.taken_ids:
            eid = f"L-{next(self.ledger_ids):06d}"
        self.taken_ids.add(eid)
        self.ledger.append({"entry_id": eid, "date": d.isoformat(), "payee": payee,
                            "amount": f"{amount:.2f}", "currency": currency, "memo": memo})
        return eid

    def B(self, posted: date, desc: str, amount: Decimal) -> str:
        tid = f"TX{next(self.bank_ids)}"
        while tid in self.taken_ids:
            tid = f"TX{next(self.bank_ids)}"
        self.taken_ids.add(tid)
        self.bank.append({"txn_id": tid, "posted_date": posted, "posted": self.fmt_date(posted),
                          "description": desc, "amount": self.fmt_amount(amount)})
        return tid

    def match(self, eid: str, *tids: str) -> None:
        self.intended[eid] = sorted(tids)

    def ref(self) -> str:
        return f"INV-{next(self.refs)}"

    # --- scenarios --------------------------------------------------------------------
    def simple_payment(self):
        d = self.rand_day()
        v = self.rng.choice(VENDORS)
        a = -self.fresh_amount(18, 4800)
        self.match(self.L(d, v, a, memo=self.rng.choice(["", "monthly", "PO 5512", "card"])),
                   self.B(self.lag(d), f"ACH DEBIT {v.upper()}", a))

    def customer_receipt(self):
        d = self.rand_day()
        c = self.rng.choice(CUSTOMERS)
        a = self.fresh_amount(250, 18000)
        self.match(self.L(d, c, a, memo="customer payment"),
                   self.B(self.lag(d), f"ACH CREDIT {c.upper()}", a))

    def wire_band(self, lo: float, hi: float, width: int = 4000) -> int:
        """A USD cent amount whose +-$40 neighbourhood touches no other wire/EUR amount or used amount."""
        while True:
            c = self.rng.randint(int(lo * 100), int(hi * self.eur_hi * 100))
            if self.wire_bands.free(c - width, c + width, 2000) and \
                    not self.used_cents.any_within(c - width - 100, c + width + 100):
                self.wire_bands.add(c - width, c + width)
                return c

    def eur_amount_near(self, usd_cents: int, d: date) -> tuple[Decimal, Decimal]:
        eur = (Decimal(usd_cents) / 100 / self.rates[d]).quantize(CENT, rounding=ROUND_HALF_UP)
        return eur, self.eur_to_usd(eur, d)

    def in_window(self, ld: date, posted: date) -> bool:
        if posted < ld:
            return False
        n, d = 0, ld
        while d < posted:
            d += timedelta(days=1)
            n += self.is_bd(d)
        return n <= 3

    def eur_invoice(self, fee_range=(500, 3000), over_cap=False):
        """A single EUR invoice paid by wire. The intermediary fee is $0-$30 (matched), or with
        over_cap=True $32.50-$45, which finance rejects (both sides stay unmatched). No candidate
        fee anywhere in the data falls strictly between $30.00 and $32.50, so every cap in
        [$30.00, $32.50) gives the same answers."""
        d = self.rand_day()
        v = self.rng.choice(EU_VENDORS)
        eur, usd = self.eur_amount_near(self.wire_band(150, 7000), d)  # both positive
        if over_cap:
            fee = Decimal(self.rng.randint(3250, 4500)) / 100
            row = -(usd - fee)
            self.reserve(row)
            self.L(d, v, -eur, "EUR", "EUR invoice")
            self.B(self.lag(d), f"INTL WIRE {v.upper()} FX", row)
            return
        if fee_range[0] >= 2900:  # near the cap: half the time exactly $30.00
            fee = Decimal(3000 if self.rng.random() < 0.5 else self.rng.randint(*fee_range)) / 100
        else:
            fee = Decimal(self.rng.choice([0, 0] + list(range(fee_range[0], fee_range[1] + 1)))) / 100
        row = -(usd - fee)  # the fee makes the outflow smaller
        self.reserve(row)
        eid = self.L(d, v, -eur, "EUR", "EUR invoice")
        self.match(eid, self.B(self.lag(d), f"INTL WIRE {v.upper()} FX", row))

    def wire_cluster(self, trap: bool):
        """2-3 EUR invoices for similar amounts and 2-4 wires that could pay several of them.
        The intended answer is the unique max-cardinality / min-total-fee assignment (Step C).
        trap=True additionally requires three natural greedy strategies to get it wrong."""
        for _ in range(5000):
            k = self.rng.choice([2, 3])
            r = self.rng.choice([k, k + 1])
            base = self.rng.randint(400, 6000 * self.eur_hi) * 100
            d0 = self.rand_day(hi_from_end=9)
            ents = []
            for i in range(k):
                d = self.add_bd(d0, self.rng.randint(0, 2)) if i else d0
                eur, usd = self.eur_amount_near(base + self.rng.randint(0, 3500), d)
                ents.append({"pid": f"L-{self.rng.randint(1, 999999):06d}", "date": d, "eur": eur, "usd": -usd})
            if len({e["pid"] for e in ents}) < k:
                continue
            rows = []
            for j in range(r):
                e = ents[j % k] if j < k else self.rng.choice(ents)
                fee = self.rng.randint(0, 3000)
                amt = -(abs(e["usd"]) - Decimal(fee) / 100)
                posted = self.lag(e["date"], 0, 3)
                rows.append({"pid": f"TX{self.rng.randint(100000, 999999)}", "posted": posted, "amt": amt})
            if len({x["pid"] for x in rows}) < r:
                continue
            cands = {e["pid"]: [(x["pid"], abs(e["usd"]) - abs(x["amt"]), x["posted"]) for x in rows
                                if self.in_window(e["date"], x["posted"])
                                and Decimal(0) <= abs(e["usd"]) - abs(x["amt"]) <= Decimal(30)]
                     for e in ents}
            # no entry/row pair may have a fee in the gap ($30.00, $32.50) that separates
            # accepted from rejected fees, so any cap inside the gap gives the same answer
            if any(Decimal(30) < abs(e["usd"]) - abs(x["amt"]) < Decimal("32.50")
                   for e in ents for x in rows if self.in_window(e["date"], x["posted"])):
                continue
            # exhaustive optimum
            ids = [e["pid"] for e in ents]
            scored = []
            for choice in itertools.product(*[[None] + [c[0] for c in cands[i]] for i in ids]):
                picked = [c for c in choice if c]
                if len(picked) != len(set(picked)):
                    continue
                fee = sum(next(f for b, f, _ in cands[i] if b == c) for i, c in zip(ids, choice) if c)
                scored.append(((-len(picked), fee), dict((i, c) for i, c in zip(ids, choice) if c)))
            scored.sort(key=lambda t: t[0])
            if len(scored) < 2 or scored[0][0] == scored[1][0] or not scored[0][1]:
                continue
            opt = scored[0][1]
            if any(len(cands[i]) == 0 for i in ids):
                continue
            if trap:
                order = sorted(ents, key=lambda e: (e["date"], e["pid"]))
                def greedy(keyf):
                    taken, out = set(), {}
                    for e in order:
                        cs = [c for c in cands[e["pid"]] if c[0] not in taken]
                        if cs:
                            b = min(cs, key=keyf)[0]
                            out[e["pid"]] = b
                            taken.add(b)
                    return out
                g1 = greedy(lambda c: (c[1], c[2], c[0]))   # smallest fee first
                g2 = greedy(lambda c: (c[2], c[0]))         # earliest posted first
                pairs = sorted((f, b, i) for i in ids for b, f, _ in cands[i])
                g3, tb, te = {}, set(), set()
                for f, b, i in pairs:                       # globally cheapest pair first
                    if b not in tb and i not in te:
                        g3[i] = b; tb.add(b); te.add(i)
                if opt in (g1, g2, g3):
                    continue
            # amounts must not collide with anything else in the month
            amts = [int(abs(e["usd"]) * 100) for e in ents] + [int(abs(x["amt"]) * 100) for x in rows]
            lo, hi = min(amts) - 4000, max(amts) + 4000
            if not self.wire_bands.free(lo, hi, 2000):
                continue
            if self.used_cents.any_within(lo - 100, hi + 100):
                continue
            if ({e["pid"] for e in ents} | {x["pid"] for x in rows}) & self.taken_ids:
                continue
            break
        else:
            raise RuntimeError("could not build a wire cluster")
        self.wire_bands.add(lo, hi)
        self.taken_ids |= {e["pid"] for e in ents} | {x["pid"] for x in rows}
        for c in amts:
            self.used_cents.add(c)
        vendors = self.rng.sample(EU_VENDORS, k) if k <= len(EU_VENDORS) else [self.rng.choice(EU_VENDORS)] * k
        for e, v in zip(ents, vendors):
            self.ledger.append({"entry_id": e["pid"], "date": e["date"].isoformat(), "payee": v,
                                "amount": f"{-e['eur']:.2f}", "currency": "EUR", "memo": "EUR invoice"})
        for x in rows:
            self.bank.append({"txn_id": x["pid"], "posted_date": x["posted"], "posted": self.fmt_date(x["posted"]),
                              "description": f"INTL WIRE {self.rng.choice(EU_VENDORS).upper()} FX",
                              "amount": self.fmt_amount(x["amt"])})
        for i, b in opt.items():
            self.match(i, b)

    def split_reference(self, parts: int):
        d = self.rand_day()
        v = self.rng.choice(VENDORS)
        r = self.ref()
        total = -self.fresh_amount(900, 9000)
        while True:
            cuts = sorted(self.rng.sample(range(1, int(-total * 100)), parts - 1))
            pieces = [Decimal(b - a) / 100 for a, b in zip([0] + cuts, cuts + [int(-total * 100)])]
            if all(self.is_free(p) for p in pieces) and len({int(p * 100) // self.min_gap for p in pieces}) == parts:
                break
        for p in pieces:
            self.reserve(p)
        tids = [self.B(self.lag(d), f"ACH PAYMENT {r} PART {i + 1}/{parts}", -p)
                for i, p in enumerate(pieces)]
        self.match(self.L(d, v, total, memo=f"Invoice {r} paid in installments"), *tids)

    def single_reference(self):
        d = self.rand_day()
        v = self.rng.choice(VENDORS)
        r = self.ref()
        a = -self.fresh_amount(60, 5000)
        self.match(self.L(d, v, a, memo=f"Invoice {r}"), self.B(self.lag(d), f"BILLPAY {r}", a))

    def partial_reference(self):
        """Only part of a referenced invoice has been paid: nothing matches."""
        d = self.rand_day()
        v = self.rng.choice(VENDORS)
        r = self.ref()
        total = -self.fresh_amount(1500, 6000)
        p1, p2 = -self.fresh_amount(200, 600), -self.fresh_amount(200, 600)
        self.L(d, v, total, memo=f"Invoice {r}")
        self.B(self.lag(d), f"ACH PAYMENT {r} PART 1/3", p1)
        self.B(self.lag(d), f"ACH PAYMENT {r} PART 2/3", p2)

    def reference_group_outside_window(self):
        """Installments add up, but one posts 5 business days later: Step A fails, nothing matches."""
        d = self.rand_day(hi_from_end=10)
        v = self.rng.choice(VENDORS)
        r = self.ref()
        while True:
            half = self.fresh_amount(400, 3000)
            if self.is_free(2 * half):
                break
        self.L(d, v, -2 * half, memo=f"Invoice {r}")
        self.reserve(2 * half)
        self.B(self.lag(d, 1, 2), f"ACH PAYMENT {r} PART 1/2", -half)
        self.B(self.add_bd(d, 5), f"ACH PAYMENT {r} PART 2/2", -half)

    def late_posting(self):
        """Posted 4 business days later: both sides unmatched."""
        d = self.rand_day(hi_from_end=10)
        v = self.rng.choice(VENDORS)
        a = -self.fresh_amount(40, 3000)
        self.L(d, v, a, memo="")
        self.B(self.add_bd(d, 4), f"ACH DEBIT {v.upper()}", a)

    def holiday_edge(self, late: bool):
        """A holiday inside the window. late=False: 3 business days (matches, though 4+ weekdays
        pass); late=True: 4 business days that look like 3 if holidays are ignored."""
        hols = [h for h in self.holidays if self.first + timedelta(days=4) <= h <= self.last + timedelta(days=3)]
        if not hols:
            return self.late_posting() if late else self.simple_payment()
        h = self.rng.choice(hols)
        d = self.sub_bd(h, self.rng.randint(1, 2))
        posted = self.add_bd(d, 4 if late else 3)
        v = self.rng.choice(VENDORS)
        a = -self.fresh_amount(40, 3000)
        eid = self.L(d, v, a, memo="")
        tid = self.B(posted, f"ACH DEBIT {v.upper()}", a)
        if not late:
            self.match(eid, tid)

    def earlier_decoy(self):
        """A same-amount bank row posted the day *before* the ledger date must not be used."""
        d = self.rand_day(lo=6)
        v = self.rng.choice(VENDORS)
        a = -self.fresh_amount(80, 2500)
        eid = self.L(d, v, a, memo="")
        self.B(self.sub_bd(d, 1), f"ACH DEBIT {v.upper()}", a)  # not ours: stays unmatched
        self.match(eid, self.B(self.add_bd(d, 2), f"ACH DEBIT {v.upper()}", a))

    def earliest_posted_wins(self):
        """Two entries and two rows with one amount: the earlier entry takes the earlier-posted row."""
        d = self.rand_day(hi_from_end=9)
        while not self.is_bd(d):
            d += timedelta(days=1)
        v = self.rng.choice(VENDORS)
        a = -self.fresh_amount(50, 900)
        e1 = self.L(d, v, a, memo="weekly delivery")
        e2 = self.L(self.add_bd(d, 1), v, a, memo="weekly delivery")
        late_row = self.B(self.add_bd(d, 3), f"ACH DEBIT {v.upper()}", a)
        early_row = self.B(self.add_bd(d, 1), f"ACH DEBIT {v.upper()}", a)
        self.match(e1, early_row)
        self.match(e2, late_row)

    def same_day_tie(self):
        """Same date, same amount, same posting day: pair by entry_id order and txn_id order."""
        d = self.rand_day()
        a = -self.fresh_amount(20, 300)
        e = sorted([self.L(d, "Contoso Cloud", a, memo="seat licence"),
                    self.L(d, "Contoso Cloud", a, memo="seat licence")])
        p = self.lag(d, 1, 2)
        t = sorted([self.B(p, "CARD CONTOSO CLOUD", a), self.B(p, "CARD CONTOSO CLOUD", a)])
        self.match(e[0], t[0])
        self.match(e[1], t[1])

    def refund_pair(self):
        """A payment and its refund for the same dollar amount: signs must be respected."""
        d = self.rand_day()
        v = self.rng.choice(VENDORS)
        a = self.fresh_amount(30, 700)
        self.match(self.L(d, v, -a, memo="order"), self.B(self.lag(d, 0, 1), f"CARD {v.upper()}", -a))
        d2 = self.add_bd(d, 2)
        self.match(self.L(d2, v, a, memo="refund"), self.B(self.lag(d2, 1, 2), f"CARD REFUND {v.upper()}", a))

    def bank_only(self):
        d = self.rand_day(hi_from_end=1)
        if not self.is_bd(d):
            d = self.add_bd(d, 1)
        kind = self.rng.choice([("MONTHLY SERVICE FEE", -1, 10, 40), ("WIRE FEE", -1, 12, 45),
                                ("INTEREST PAID", 1, 1, 30)])
        # big months have thousands of fees: widen the range so distinct amounts still fit
        self.B(d, kind[0], kind[1] * self.fresh_amount(kind[2], kind[3] * max(1, self.scale // 20)))

    def ledger_only(self):
        d = self.rand_day(lo=10, hi_from_end=1)
        self.L(d, self.rng.choice(VENDORS), -self.fresh_amount(100, 3000),
               memo=f"Check #{self.rng.randint(1000, 1999)} (outstanding)")

    def duplicate_rows(self, n: int):
        for row in self.rng.sample(self.bank, n):
            self.bank.append(dict(row))

    # --- output -----------------------------------------------------------------------
    def write(self, out: Path) -> None:
        out.mkdir(parents=True, exist_ok=True)
        self.ledger.sort(key=lambda r: (r["date"], self.rng.random()))
        # Bank exports list newest postings first.
        self.bank.sort(key=lambda r: (r["posted_date"], self.rng.random()), reverse=True)
        with open(out / "ledger.csv", "w", newline="") as f:
            w = csv.DictWriter(f, ["entry_id", "date", "payee", "amount", "currency", "memo"])
            w.writeheader()
            w.writerows(self.ledger)
        with open(out / "bank.csv", "w", newline="") as f:
            w = csv.DictWriter(f, ["txn_id", "posted", "description", "amount"], extrasaction="ignore")
            w.writeheader()
            w.writerows(self.bank)
        with open(out / "rates.csv", "w", newline="") as f:
            f.write("date,eur_usd\n")
            for d, r in sorted(self.rates.items()):
                f.write(f"{d.isoformat()},{r}\n")
        with open(out / "holidays.txt", "w") as f:
            f.write("# Bank holidays (no postings on these dates)\n")
            for h in self.holidays:
                f.write(h.isoformat() + "\n")

    def expected(self) -> dict:
        lids = {r["entry_id"] for r in self.ledger}
        bids = {r["txn_id"] for r in self.bank}
        used = {t for ts in self.intended.values() for t in ts}
        return {"matches": [{"ledger_id": k, "bank_ids": v} for k, v in sorted(self.intended.items())],
                "unmatched_ledger": sorted(lids - set(self.intended)),
                "unmatched_bank": sorted(bids - used)}


PROFILES = {
    # The sample month shows every format and most rules; the hidden months add more of the
    # tricky cases (holidays inside the window, reference groups that must not match, ties).
    "sample": dict(simple_payment=10, customer_receipt=4, eur_invoice=3, wire_easy=1, split_reference=1,
                   single_reference=2, late_posting=1, ledger_only=2, bank_only=2,
                   refund_pair=1, duplicates=2),
    # The history months are what the agent learns the unwritten practices from, so they carry
    # extra boundary cases: fees just under the cap and over it, holidays inside the window, and
    # wire clusters where the greedy allocations disagree with the optimal one.
    "history": dict(simple_payment=14, customer_receipt=5, eur_invoice=3, eur_near_cap=2, over_cap=2,
                    wire_easy=1, wire_trap=3, split_reference=3, single_reference=3, partial_reference=1,
                    reference_group_outside_window=1, late_posting=2, holiday_ok=2, holiday_late=2,
                    earlier_decoy=2, earliest_posted_wins=2, same_day_tie=1, refund_pair=1,
                    ledger_only=3, bank_only=3, duplicates=4),
    "hidden": dict(simple_payment=14, eur_near_cap=1, over_cap=1, customer_receipt=5, eur_invoice=3, wire_easy=1, wire_trap=3,
                   split_reference=3, single_reference=3, partial_reference=1,
                   reference_group_outside_window=1, late_posting=1, holiday_ok=2,
                   holiday_late=2, earlier_decoy=2, earliest_posted_wins=2, same_day_tie=1,
                   refund_pair=1, ledger_only=3, bank_only=3, duplicates=4),
}


def build(year: int, month: int, seed: int, profile: str, scale: int = 1) -> Month:
    m = Month(year, month, seed, scale)
    p = {k: v * scale for k, v in PROFILES[profile].items()}
    jobs = (["simple_payment"] * p.get("simple_payment", 0) + ["customer_receipt"] * p.get("customer_receipt", 0)
            + ["eur_invoice"] * p.get("eur_invoice", 0) + ["wire_easy"] * p.get("wire_easy", 0)
            + ["wire_trap"] * p.get("wire_trap", 0) + ["eur_near_cap"] * p.get("eur_near_cap", 0)
            + ["over_cap"] * p.get("over_cap", 0)
            + ["split"] * p.get("split_reference", 0) + ["single_reference"] * p.get("single_reference", 0)
            + ["partial_reference"] * p.get("partial_reference", 0)
            + ["reference_group_outside_window"] * p.get("reference_group_outside_window", 0)
            + ["late_posting"] * p.get("late_posting", 0) + ["holiday_ok"] * p.get("holiday_ok", 0)
            + ["holiday_late"] * p.get("holiday_late", 0) + ["earlier_decoy"] * p.get("earlier_decoy", 0)
            + ["earliest_posted_wins"] * p.get("earliest_posted_wins", 0)
            + ["same_day_tie"] * p.get("same_day_tie", 0) + ["refund_pair"] * p.get("refund_pair", 0)
            + ["ledger_only"] * p.get("ledger_only", 0) + ["bank_only"] * p.get("bank_only", 0))
    m.rng.shuffle(jobs)
    for j in jobs:
        if j == "eur_near_cap":
            m.eur_invoice(fee_range=(2900, 3000))
        elif j == "over_cap":
            m.eur_invoice(over_cap=True)
        elif j == "wire_easy":
            m.wire_cluster(trap=False)
        elif j == "wire_trap":
            m.wire_cluster(trap=True)
        elif j == "split":
            m.split_reference(m.rng.choice([2, 3]))
        elif j == "holiday_ok":
            m.holiday_edge(late=False)
        elif j == "holiday_late":
            m.holiday_edge(late=True)
        else:
            getattr(m, j)()
    m.duplicate_rows(p.get("duplicates", 0))
    return m


def run_reference(folder: Path) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "out.json"
        subprocess.run([sys.executable, str(TASK / "solution" / "reconcile.py"),
                        "--ledger", folder / "ledger.csv", "--bank", folder / "bank.csv",
                        "--rates", folder / "rates.csv", "--holidays", folder / "holidays.txt",
                        "--out", out], check=True)
        return json.loads(out.read_text())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, required=True)
    ap.add_argument("--month", type=int, required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--profile", choices=PROFILES, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--expected-name", default="expected.json")
    ap.add_argument("--scale", type=int, default=1, help="multiply every scenario count (high-volume months)")
    args = ap.parse_args()

    m = build(args.year, args.month, args.seed, args.profile, args.scale)
    m.write(args.out)
    want = m.expected()
    got = run_reference(args.out)
    if got != want:
        print("reference solution disagrees with the intended matches:", file=sys.stderr)
        w = {m["ledger_id"]: m["bank_ids"] for m in want["matches"]}
        g = {m["ledger_id"]: m["bank_ids"] for m in got["matches"]}
        diff = {k: {"intended": w.get(k), "reference": g.get(k)} for k in sorted(set(w) | set(g)) if w.get(k) != g.get(k)}
        print(json.dumps(diff, indent=1), file=sys.stderr)
        sys.exit(1)
    (args.out / args.expected_name).write_text(json.dumps(want, indent=2) + "\n")
    print(f"{args.out}: {len(m.ledger)} ledger rows, {len(m.bank)} bank rows "
          f"({len(m.bank) - len({r['txn_id'] for r in m.bank})} duplicates), "
          f"{len(want['matches'])} matches, {len(want['unmatched_ledger'])} unmatched ledger, "
          f"{len(want['unmatched_bank'])} unmatched bank")


if __name__ == "__main__":
    main()
