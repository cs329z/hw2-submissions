"""Generate the data and the answer keys for the bank-reconciliation task.

Run from this folder:  python3 make_data.py

Every special case (duplicate, void, bounced check, ...) is planted on purpose, so the
correct reconciliation is known by construction, not computed by a reconciler. The
script writes:
  environment/data/2026-10/   October, the month the agent can see
  tests/data/2026-10/         a clean copy of October for the verifier
  tests/data/2026-11/         November, which only the verifier uses
  tests/expected/2026-10.json and 2026-11.json   the correct answers
"""

import csv
import json
import random
from datetime import date, timedelta
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).parent
MAX_DEPOSIT_DAYS = 3  # POLICY.md: a customer deposit posts 0-3 days after our entry
RATE_CHANGE = date(2026, 11, 1)  # docs/spruce_pricing_notice.txt: 2.65% before, 2.75% from this payout date
STALE_AFTER_DAYS = 60  # POLICY.md: a check still open more than 60 days after it was written is stale
BANK_HOLIDAYS = {date(2026, 10, 12), date(2026, 11, 11), date(2026, 11, 26), date(2026, 12, 25)}
CUSTOMERS = ["Alpine Retail Co", "Summit Gear LLC", "Trailhead Sports", "Riverbend Outfitters",
             "Blue Ridge Supply", "Lakeside Camping", "Northstar Bikes", "Canyon Climbing Gym",
             "Pinecrest Lodge", "Granite Peak Store"]
VENDORS = ["Mountain Freight", "Evergreen Textiles", "Copper Kettle Printing", "Harborline Packaging",
           "Sierra Wholesale", "Juniper Office Supply", "Basecamp Logistics", "Fernwood Utilities"]


def fmt(amount_cents, thousands=False):
    """1234567 -> '12345.67' (ledger) or '12,345.67' (bank)."""
    return f"{amount_cents / 100:,.2f}" if thousands else f"{amount_cents / 100:.2f}"


def is_business_day(d):
    return d.weekday() < 5 and d not in BANK_HOLIDAYS


def next_business_day(d):
    d += timedelta(days=1)
    while not is_business_day(d):
        d += timedelta(days=1)
    return d


def fee_basis_points(payday):
    return 265 if payday < RATE_CHANGE else 275


def card_fee(gross_cents, payday):
    """The rate in effect on the payout date, rounded half up to the cent (exact integer math)."""
    return (gross_cents * fee_basis_points(payday) + 5000) // 10000


class Month:
    """Collects one month's ledger entries, bank lines and expected answers."""

    def __init__(self, year, month, seed, book_opening, prior):
        self.year, self.month = year, month
        self.rng = random.Random(seed)
        self.book_opening = book_opening  # cents
        self.prior = prior  # items still open at the end of last month
        self.ledger = []  # dicts: date, reference, description, amount (+ = money in), tag
        self.bank = []  # dicts: date, description, amount (+ = money in), tag, entries
        self.last_day = (date(year + month // 12, month % 12 + 1, 1) - timedelta(days=1)).day

    def day(self, d):
        return f"{self.year}-{self.month:02d}-{d:02d}"

    def amount(self, low, high):
        return round(self.rng.uniform(low, high) * 100)

    def add_ledger(self, d, reference, description, amount, tag="routine"):
        entry = {"date": self.day(d), "reference": reference, "description": description,
                 "amount": amount, "tag": tag}
        self.ledger.append(entry)
        return entry

    def add_bank(self, d, description, amount, tag="cleared", entries=()):
        """A bank line; the bank only posts on business days, so later days roll forward."""
        posted = date(self.year, self.month, d)
        while not is_business_day(posted):
            posted += timedelta(days=1)
        assert posted.month == self.month, f"{description} would post next month"
        line = {"date": posted.isoformat(), "description": description, "amount": amount,
                "tag": tag, "entries": list(entries)}
        self.bank.append(line)
        return line

    def deposit_post_day(self, d, max_lag):
        """A business day 0..max_lag days after d on which a customer deposit can post."""
        options = [d + k for k in range(max_lag + 1)
                   if d + k <= self.last_day and is_business_day(date(self.year, self.month, d + k))]
        if not options:  # e.g. a Saturday before a Monday holiday: allow up to 3 days
            options = [d + k for k in range(MAX_DEPOSIT_DAYS + 1)
                       if d + k <= self.last_day and is_business_day(date(self.year, self.month, d + k))]
        return self.rng.choice(options)

    # ----- the kinds of transactions ------------------------------------------------
    def deposit(self, d, invoice, customer, amount, clears_on=None, tag="routine"):
        """Customer check deposited; clears_on=None means still in transit (or batched)."""
        entry = self.add_ledger(d, invoice, f"Customer payment - {customer} ({invoice})", amount, tag)
        if clears_on is not None:
            self.bank_deposit(clears_on, [entry])
        return entry

    def bank_deposit(self, d, entries):
        """One bank deposit line for one or more of our deposits. The bank shows only its own
        deposit number (filled in later, in posting order), not our invoice numbers."""
        label = self.rng.choice(["DEPOSIT", "REMOTE DEPOSIT"])
        return self.add_bank(d, f"{label} #", sum(e["amount"] for e in entries), entries=entries)

    def check(self, d, number, vendor, amount, clears_on=None, bank_amount=None, tag="routine"):
        """Check written to a vendor; clears_on=None means still outstanding."""
        entry = self.add_ledger(d, str(number), f"Check {number} - {vendor}", -amount, tag)
        if clears_on is not None:
            paid = amount if bank_amount is None else bank_amount
            self.add_bank(clears_on, f"CHECK {number}", -paid, entries=[entry])
        return entry

    def ach(self, d, ach_id, payee, amount, lag=1):
        """Electronic payment; these always clear within a day or two."""
        entry = self.add_ledger(d, ach_id, f"ACH payment - {payee} ({ach_id})", -amount)
        self.add_bank(d + lag, f"ACH DEBIT {payee.upper()} {ach_id.replace('-', '')}", -amount,
                      entries=[entry])
        return entry

    def card_sales(self, low=800, high=4200):
        """One gross card-sales entry for every day of the month."""
        return {d: self.add_ledger(d, f"CARD-{self.month:02d}{d:02d}",
                                   f"Card sales {self.month:02d}/{d:02d} (gross)", self.amount(low, high))
                for d in range(1, self.last_day + 1)}

    def card_payouts(self):
        """POLICY.md: each day's card sales are paid out on the next business day after it;
        days paid out on the same business day form one payout, net of the processor's fee."""
        items = [i for i in self.prior["deposits_in_transit"] if i["reference"].startswith("CARD-")]
        items += [e for e in self.ledger if e["reference"].startswith("CARD-") and e["tag"] != "duplicate"]
        groups = {}
        for item in items:
            groups.setdefault(next_business_day(date.fromisoformat(item["date"])), []).append(item)
        self.payouts = groups
        for payday, group in sorted(groups.items()):
            gross = sum(i["amount"] for i in group)
            if payday.month != self.month:  # paid out next month: still in transit
                for item in group:
                    item["tag"] = "in_transit"
                continue
            fee = card_fee(gross, payday)
            line = self.add_bank(payday.day, "SPRUCE PAYMENTS SETTLEMENT", gross - fee, tag="card", entries=group)
            line["fee"] = fee

    # ----- checks that keep the answer key the only correct answer --------------------
    def check_unique_references(self):
        """Each reference points to one transaction (duplicates and voids aside)."""
        refs = [e["reference"] for e in self.ledger if e["tag"] not in ("duplicate", "void")]
        refs += [i["reference"] for i in self.prior["deposits_in_transit"] + self.prior["outstanding_checks"]]
        assert len(refs) == len(set(refs)), "a reference is used by two transactions"

    def check_deposits_unambiguous(self):
        """Apply POLICY.md's deposit rule by brute force. Each bank deposit line can fit several
        combinations of our same-day entries posted 0-3 days earlier, but there must be exactly
        one way to match ALL of the month's bank deposits at once (each entry used at most
        once), and it must be the one we planted. The pool deliberately includes card sales
        and VOID entries, so that even a matcher confusing them for deposits finds no other
        complete matching."""
        ours = [e for e in self.ledger if e["amount"] > 0 and e["tag"] != "duplicate"]
        ours += self.prior["deposits_in_transit"]
        lines = [b for b in self.bank if b["description"].startswith(("DEPOSIT", "REMOTE DEPOSIT"))]
        options = []
        for line in lines:
            posted = date.fromisoformat(line["date"])
            window = [e for e in ours
                      if 0 <= (posted - date.fromisoformat(e["date"])).days <= MAX_DEPOSIT_DAYS]
            fits = []
            for day in {e["date"] for e in window}:
                group = [e for e in window if e["date"] == day]
                for size in range(1, len(group) + 1):
                    fits += [frozenset(map(id, c)) for c in combinations(group, size)
                             if sum(e["amount"] for e in c) == line["amount"]]
            assert fits, f"{line['description']} on {line['date']}: nothing fits"
            options.append(fits)
        solutions = []

        def search(i, used, chosen):
            if len(solutions) > 1:
                return
            if i == len(lines):
                solutions.append(chosen)
                return
            for combo in options[i]:
                if not combo & used:
                    search(i + 1, used | combo, chosen + [combo])

        search(0, frozenset(), [])
        assert len(solutions) == 1, f"{len(solutions)} complete matchings of the bank deposits"
        planted = [frozenset(map(id, line["entries"])) for line in lines]
        assert solutions[0] == planted, "the only complete matching is not the planted one"
        self.ambiguous_lines = sum(len(o) > 1 for o in options)

    # ----- writing files ------------------------------------------------------------
    def finish(self, out_dirs, expected_path):
        """Assign IDs, write the three input files and the expected answers."""
        mm = f"{self.month:02d}"
        self.check_unique_references()
        self.ledger.sort(key=lambda e: e["date"])  # stable, so duplicates follow originals
        for n, entry in enumerate(self.ledger, start=1):
            entry["id"] = f"GL-{mm}-{n:03d}"
        self.bank.sort(key=lambda b: b["date"])
        prior_dit = sum(i["amount"] for i in self.prior["deposits_in_transit"])
        prior_oc = sum(i["amount"] for i in self.prior["outstanding_checks"])
        balance = self.book_opening - prior_dit + prior_oc  # last month reconciled
        slips = {}
        slip = 48201 if self.month == 10 else 48301
        batch = 7101 if self.month == 10 else 7201
        for n, line in enumerate(self.bank, start=1):
            line["id"] = f"B{mm}-{n:03d}"
            if line["description"].endswith(" #"):  # deposit slips numbered in posting order
                line["description"] += str(slip)
                for e in line["entries"]:
                    slips[id(e)] = slip
                slip += 1
            elif line["tag"] == "card":
                line["description"] += f" BATCH {batch}"
                batch += 1
            balance += line["amount"]
            line["balance"] = balance
        for line in self.bank:  # a bounced check points at the deposit it came in
            if line["description"] == "RETURNED ITEM DEP #?":
                line["description"] = f"RETURNED ITEM DEP #{slips[id(line['bounced'])]}"
        self.check_deposits_unambiguous()

        for out in out_dirs:
            out.mkdir(parents=True, exist_ok=True)
            with open(out / "ledger.csv", "w", newline="") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow(["entry_id", "date", "reference", "description", "debit", "credit"])
                w.writerow([f"GL-{mm}-000", self.day(1), "", "BALANCE FORWARD", fmt(self.book_opening), ""])
                for e in self.ledger:  # ledger convention: debit = money in, credit = money out
                    debit = fmt(e["amount"]) if e["amount"] > 0 else ""
                    credit = fmt(-e["amount"]) if e["amount"] < 0 else ""
                    w.writerow([e["id"], e["date"], e["reference"], e["description"], debit, credit])
            with open(out / "bank_statement.csv", "w", newline="") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow(["Txn ID", "Posting Date", "Description", "Debit", "Credit", "Balance"])
                for b in self.bank:  # bank convention: debit = money out, credit = money in
                    y, m, d = b["date"].split("-")
                    debit = fmt(-b["amount"], True) if b["amount"] < 0 else ""
                    credit = fmt(b["amount"], True) if b["amount"] > 0 else ""
                    w.writerow([b["id"], f"{m}/{d}/{y}", b["description"], debit, credit,
                                fmt(b["balance"], True)])
            (out / "prior_outstanding.json").write_text(json.dumps(self.prior_json(), indent=2) + "\n")

        expected = self.expected(balance)
        expected_path.parent.mkdir(parents=True, exist_ok=True)
        expected_path.write_text(json.dumps(expected, indent=2) + "\n")
        return expected

    def prior_json(self):
        def item(i):
            return {"entry_id": i["entry_id"], "date": i["date"], "reference": i["reference"],
                    "description": i["description"], "amount": i["amount"] / 100}
        return {"month": self.prior["month"],
                "deposits_in_transit": [item(i) for i in self.prior["deposits_in_transit"]],
                "outstanding_checks": [item(i) for i in self.prior["outstanding_checks"]]}

    def expected(self, bank_closing):
        """The correct reconciliation, read off the planted tags."""
        tagged = lambda tag: [e for e in self.ledger if e["tag"] == tag]
        dit = tagged("in_transit") + [i for i in self.prior["deposits_in_transit"] if i.get("open")]
        still_open = tagged("outstanding") + [i for i in self.prior["outstanding_checks"] if i.get("open")]
        month_end = date(self.year, self.month, self.last_day)
        stale = [c for c in still_open
                 if (month_end - date.fromisoformat(c["date"])).days > STALE_AFTER_DAYS]
        oc = [c for c in still_open if c not in stale]
        unrecorded = [b for b in self.bank if b["tag"] == "unrecorded"]
        duplicates = tagged("duplicate")
        mismatches = [b for b in self.bank if b["tag"] == "mismatch"]
        card_fees = sum(b["fee"] for b in self.bank if b["tag"] == "card")

        book_closing = self.book_opening + sum(e["amount"] for e in self.ledger)
        adjusted_bank = bank_closing + sum(abs(i["amount"]) for i in dit) - sum(abs(i["amount"]) for i in oc)
        adjusted_book = (book_closing + sum(b["amount"] for b in unrecorded)
                         - sum(e["amount"] for e in duplicates)
                         + sum(b["amount"] - b["entries"][0]["amount"] for b in mismatches)
                         - card_fees
                         + sum(abs(c["amount"]) for c in stale))
        assert adjusted_bank == adjusted_book, "planted cases do not reconcile"
        ident = lambda i: i.get("id") or i["entry_id"]
        return {
            "month": f"{self.year}-{self.month:02d}",
            "bank_closing_balance": bank_closing / 100,
            "book_closing_balance": book_closing / 100,
            "deposits_in_transit": sorted(ident(i) for i in dit),
            "outstanding_checks": sorted(ident(i) for i in oc),
            "unrecorded_bank_items": sorted(b["id"] for b in unrecorded),
            "stale_checks": sorted(ident(c) for c in stale),
            "duplicate_ledger_entries": sorted(e["id"] for e in duplicates),
            "amount_mismatches": sorted(({"entry_id": ident(b["entries"][0]), "txn_id": b["id"]}
                                         for b in mismatches), key=lambda m: m["entry_id"]),
            "card_fees": card_fees / 100,
            "adjusted_bank_balance": adjusted_bank / 100,
            "adjusted_book_balance": adjusted_book / 100,
            "difference": (adjusted_bank - adjusted_book) / 100,
        }

    def still_open(self, expected):
        """Items to carry into next month's prior_outstanding.json."""
        by_id = {e["id"]: e for e in self.ledger}
        by_id.update({i["entry_id"]: i for i in self.prior["deposits_in_transit"] + self.prior["outstanding_checks"]})

        def item(i):
            return {"entry_id": i.get("id") or i["entry_id"], "date": i["date"], "reference": i["reference"],
                    "description": i["description"], "amount": abs(i["amount"])}
        return {"month": f"{self.year}-{self.month:02d}",
                "deposits_in_transit": [item(by_id[i]) for i in expected["deposits_in_transit"]],
                "outstanding_checks": [item(by_id[i]) for i in expected["outstanding_checks"]]}


def routine(m, days, n_deposits, n_checks, invoice, check_no):
    """Ordinary activity that clears normally; returns the next invoice and check numbers."""
    for _ in range(n_deposits):
        d = m.rng.randint(*days)
        m.deposit(d, f"INV-{invoice}", m.rng.choice(CUSTOMERS), m.amount(300, 6500),
                  clears_on=m.deposit_post_day(d, max_lag=2))
        invoice += 1
    for _ in range(n_checks):
        d = m.rng.randint(*days)
        m.check(d, check_no, m.rng.choice(VENDORS), m.amount(120, 4800),
                clears_on=d + m.rng.randint(2, 6))
        check_no += 1
    return invoice, check_no


def make_fee_tie(m, payday, need_round_trap):
    """Change one day of card sales so this payout's fee is exactly half a cent before
    rounding. With the fee's whole-cent part even, rounding half to even (Python's round(),
    Decimal's default) gives a different fee from POLICY.md's half up."""
    group = m.payouts_preview[payday]
    others = sum(e["amount"] for e in group[:-1])
    for delta in range(0, 20000):
        total = others + group[-1]["amount"] + delta
        bp = fee_basis_points(payday)
        exact, rest = divmod(total * bp, 10000)
        float_fee = round(round(total / 100 * bp / 10000, 2) * 100)
        if rest == 5000 and exact % 2 == 0 and (float_fee != card_fee(total, payday) or not need_round_trap):
            group[-1]["amount"] += delta
            return
    raise AssertionError("no tie found")


def preview_payouts(m):
    """Card payout groups by payout date, before the bank lines are written."""
    groups = {}
    items = [i for i in m.prior["deposits_in_transit"] if i["reference"].startswith("CARD-")]
    items += [e for e in m.ledger if e["reference"].startswith("CARD-")]
    for item in items:
        groups.setdefault(next_business_day(date.fromisoformat(item["date"])), []).append(item)
    m.payouts_preview = groups
    return groups


def october():
    prior = {"month": "2026-09",
             "deposits_in_transit": [
                 {"entry_id": "GL-09-052", "date": "2026-09-30", "reference": "INV-3302",
                  "description": "Customer payment - Pinecrest Lodge (INV-3302)", "amount": 214000},
                 {"entry_id": "GL-09-053", "date": "2026-09-30", "reference": "CARD-0930",
                  "description": "Card sales 09/30 (gross)", "amount": 248630}],
             "outstanding_checks": [
                 {"entry_id": "GL-08-061", "date": "2026-08-21", "reference": "1029",
                  "description": "Check 1029 - Fernwood Utilities", "amount": 41280, "open": True},
                 {"entry_id": "GL-09-044", "date": "2026-09-24", "reference": "1038",
                  "description": "Check 1038 - Basecamp Logistics", "amount": 125000},
                 {"entry_id": "GL-09-047", "date": "2026-09-26", "reference": "1040",
                  "description": "Check 1040 - Copper Kettle Printing", "amount": 61275},
                 {"entry_id": "GL-09-049", "date": "2026-09-28", "reference": "1041",
                  "description": "Check 1041 - Sierra Wholesale", "amount": 38650, "open": True}]}
    m = Month(2026, 10, seed=10, book_opening=4861237, prior=prior)
    # Last month's items: the deposit and check 1038 clear, 1040 is voided, 1041 stays open,
    # and 1029 (written August 21) is still open on October 31, 71 days later: stale.
    m.bank_deposit(1, [prior["deposits_in_transit"][0]])
    m.add_bank(6, "CHECK 1038", -125000)
    m.add_ledger(9, "1040", "VOID check 1040 - Copper Kettle Printing (stop payment)", 61275, tag="void")
    # A check written October 1 that the vendor never cashes: 30 days open now, 60 in November.
    m.check(1, 1042, "Juniper Office Supply", 164025, tag="outstanding")

    m.card_sales()
    invoice, check_no = routine(m, (2, 24), n_deposits=12, n_checks=9, invoice=3305, check_no=1043)
    m.ach(1, "ACH-2001", "Gusto Payroll", 1843210)
    m.ach(15, "ACH-2002", "Gusto Payroll", 1851044)
    m.ach(2, "ACH-2003", "Westbrook Properties Rent", 650000, lag=0)
    m.ach(20, "ACH-2004", "Fernwood Utilities", 48233)

    # Planted cases.
    dup = m.deposit(13, f"INV-{invoice}", "Lakeside Camping", 287560, clears_on=14)
    m.add_ledger(13, dup["reference"], dup["description"], dup["amount"], tag="duplicate")
    invoice += 1
    bounced = m.deposit(7, f"INV-{invoice}", "Northstar Bikes", 117500, clears_on=8)
    m.add_bank(13, "RETURNED ITEM DEP #?", -117500, tag="unrecorded")["bounced"] = bounced
    invoice += 1
    # Three deposits on the 20th: two went to the bank together, the third separately.
    a = m.deposit(20, f"INV-{invoice}", "Canyon Climbing Gym", 94200)
    b = m.deposit(20, f"INV-{invoice + 1}", "Granite Peak Store", 236015)
    m.deposit(20, f"INV-{invoice + 2}", "Blue Ridge Supply", 151880, clears_on=22)
    m.bank_deposit(21, [a, b])
    invoice += 3
    # Two bank deposits that only work out together. The first (3,250.00 on the 28th) also
    # fits the single 3,250.00 deposit of the 26th, but that one is needed by the second
    # (4,125.40 on the 29th), so the first must be the 1,250.00 + 2,000.00 of the 27th.
    big = m.deposit(26, f"INV-{invoice}", "Summit Gear LLC", 325000)
    extra = m.deposit(26, f"INV-{invoice + 1}", "Pinecrest Lodge", 87540)
    p1 = m.deposit(27, f"INV-{invoice + 2}", "Alpine Retail Co", 125000)
    p2 = m.deposit(27, f"INV-{invoice + 3}", "Riverbend Outfitters", 200000)
    m.bank_deposit(28, [p1, p2])
    m.bank_deposit(29, [big, extra])
    invoice += 4
    m.check(16, check_no, "Evergreen Textiles", 148200, clears_on=21, bank_amount=142800)  # transposed
    m.bank[-1]["tag"] = "mismatch"
    check_no += 1
    m.check(14, check_no, "Juniper Office Supply", 90000, tag="void")  # voided two days later
    m.add_ledger(16, str(check_no), f"VOID check {check_no} - Juniper Office Supply", 90000, tag="void")
    check_no += 1
    m.add_bank(15, "ACH DEBIT CLOUDSOFT SUBSCRIPTION", -12900, tag="unrecorded")
    m.add_bank(22, "ACH CREDIT SUMMIT GEAR LLC", 345000, tag="unrecorded")
    m.add_bank(30, "MONTHLY SERVICE FEE", -2500, tag="unrecorded")
    m.add_bank(30, "INTEREST PAYMENT", 1482, tag="unrecorded")
    m.deposit(30, f"INV-{invoice}", "Trailhead Sports", 412075, tag="in_transit")
    m.deposit(31, f"INV-{invoice + 1}", "Riverbend Outfitters", 168930, tag="in_transit")
    m.check(27, check_no, "Harborline Packaging", 223410, tag="outstanding")
    m.check(29, check_no + 1, "Mountain Freight", 77825, tag="outstanding")

    # October has no exact half-cent card fees: every payout rounds the same either way.
    for payday, group in preview_payouts(m).items():
        if sum(i["amount"] for i in group) * fee_basis_points(payday) % 10000 == 5000:
            group[-1]["amount"] += 1
    m.card_payouts()
    return m


def november(book_opening, prior):
    m = Month(2026, 11, seed=11, book_opening=book_opening, prior=prior)
    # October's customer deposits in transit both take the full 3 days to post.
    first, second = [i for i in prior["deposits_in_transit"] if i["reference"].startswith("INV-")]
    m.bank_deposit(2, [first])
    m.bank_deposit(3, [second])
    # October's open checks. 1041 (September 28) never clears: 63 days on November 30, stale.
    # 1042 (October 1) never clears either: exactly 60 days, so still only outstanding. Of the
    # two written late in October, the first clears at a different amount, the second is voided.
    by_ref = {i["reference"]: i for i in prior["outstanding_checks"]}
    by_ref["1041"]["open"] = True
    by_ref["1042"]["open"] = True
    late, stopped = sorted((i for r, i in by_ref.items() if r not in ("1041", "1042")),
                           key=lambda i: i["reference"])
    mm = m.add_bank(4, f"CHECK {late['reference']}", -(late["amount"] + 9000), tag="mismatch")
    mm["entries"] = [{"entry_id": late["entry_id"], "amount": -late["amount"]}]
    payee = stopped["description"].split(" - ")[1]
    m.add_ledger(10, stopped["reference"], f"VOID check {stopped['reference']} - {payee} (stop payment)",
                 stopped["amount"], tag="void")

    cards = m.card_sales()
    invoice, check_no = routine(m, (7, 21), n_deposits=13, n_checks=8, invoice=3330, check_no=1057)
    m.ach(2, "ACH-2005", "Gusto Payroll", 1849972)
    m.ach(16, "ACH-2006", "Gusto Payroll", 1856310)
    m.ach(3, "ACH-2007", "Westbrook Properties Rent", 650000, lag=0)
    m.ach(19, "ACH-2008", "Fernwood Utilities", 51874)

    # Planted cases: the same kinds as October, in a different mix, plus duplicates of a card
    # sales entry and of a VOID entry.
    dup = m.deposit(9, f"INV-{invoice}", "Blue Ridge Supply", 312045, clears_on=10)
    m.add_ledger(9, dup["reference"], dup["description"], dup["amount"], tag="duplicate")
    invoice += 1
    pay = m.ach(24, "ACH-2009", "Basecamp Logistics", 184300)
    m.add_ledger(24, pay["reference"], pay["description"], pay["amount"], tag="duplicate")
    card = cards[18]
    m.add_ledger(18, card["reference"], card["description"], card["amount"], tag="duplicate")
    m.check(13, check_no, "Granite Peak Store", 231500, clears_on=17, bank_amount=213500)  # transposed
    m.bank[-1]["tag"] = "mismatch"
    check_no += 1
    bounced = m.deposit(5, f"INV-{invoice}", "Pinecrest Lodge", 98850, clears_on=6)
    m.add_bank(18, "RETURNED ITEM DEP #?", -98850, tag="unrecorded")["bounced"] = bounced
    invoice += 1
    # Four deposits on the 17th: three went to the bank together, the fourth separately.
    batch = [m.deposit(17, f"INV-{invoice + k}", c, amt) for k, (c, amt) in
             enumerate([("Summit Gear LLC", 54990), ("Lakeside Camping", 127730), ("Trailhead Sports", 80015)])]
    m.deposit(17, f"INV-{invoice + 3}", "Canyon Climbing Gym", 205560, clears_on=19)
    m.bank_deposit(18, batch)
    invoice += 4
    m.deposit(20, f"INV-{invoice}", "Alpine Retail Co", 167325, clears_on=23)  # takes the full 3 days
    invoice += 1
    # Two pairs of bank deposits that only work out together, built the opposite ways round.
    # On the 6th, 2,500.00 also fits the single 2,500.00 deposit of the 5th, which the next
    # line (3,118.25) needs, so it must be the 1,500.00 + 1,000.00 of the 4th.
    p1 = m.deposit(4, f"INV-{invoice}", "Granite Peak Store", 150000)
    p2 = m.deposit(4, f"INV-{invoice + 1}", "Northstar Bikes", 100000)
    big = m.deposit(5, f"INV-{invoice + 2}", "Riverbend Outfitters", 250000)
    extra = m.deposit(5, f"INV-{invoice + 3}", "Canyon Climbing Gym", 61825)
    m.bank_deposit(6, [p1, p2])
    m.bank_deposit(6, [big, extra])
    invoice += 4
    # On the 25th, 1,800.00 also fits 1,100.00 + 700.00 of the 24th, which the line of the
    # 27th (2,222.60) needs, so it must be the single 1,800.00 deposit of the 23rd.
    single = m.deposit(23, f"INV-{invoice}", "Lakeside Camping", 180000)
    q1 = m.deposit(24, f"INV-{invoice + 1}", "Alpine Retail Co", 110000)
    q2 = m.deposit(24, f"INV-{invoice + 2}", "Blue Ridge Supply", 70000)
    q3 = m.deposit(24, f"INV-{invoice + 3}", "Summit Gear LLC", 42260)
    m.bank_deposit(25, [single])
    m.bank_deposit(27, [q1, q2, q3])
    invoice += 4
    m.check(12, check_no, "Sierra Wholesale", 265040, tag="void")
    void = m.add_ledger(13, str(check_no), f"VOID check {check_no} - Sierra Wholesale", 265040, tag="void")
    m.add_ledger(13, void["reference"], void["description"], void["amount"], tag="duplicate")
    check_no += 1
    m.add_bank(23, "ACH CREDIT RIVERBEND OUTFITTERS", 198000, tag="unrecorded")
    m.add_bank(30, "MONTHLY SERVICE FEE", -2500, tag="unrecorded")
    m.add_bank(30, "INTEREST PAYMENT", 1617, tag="unrecorded")
    m.deposit(30, f"INV-{invoice}", "Northstar Bikes", 276480, tag="in_transit")
    m.check(25, check_no, "Copper Kettle Printing", 46715, tag="outstanding")
    m.check(28, check_no + 1, "Evergreen Textiles", 310200, tag="outstanding")
    m.check(30, check_no + 2, "Basecamp Logistics", 92560, tag="outstanding")

    # Two payouts whose fee is exactly half a cent before rounding (see make_fee_tie):
    # the Veterans Day payout (Nov 10 and 11, paid Nov 12) and the Thanksgiving weekend
    # payout (Nov 27 to 29, paid Nov 30). All November payouts use the new 2.75% rate,
    # including November 2's, which also pays out October 30 and 31.
    preview_payouts(m)
    make_fee_tie(m, date(2026, 11, 12), need_round_trap=True)
    make_fee_tie(m, date(2026, 11, 30), need_round_trap=False)
    m.card_payouts()
    return m


def main():
    octo = october()
    exp_oct = octo.finish([HERE / "environment/data/2026-10", HERE / "tests/data/2026-10"],
                          HERE / "tests/expected/2026-10.json")
    nov = november(round(exp_oct["adjusted_book_balance"] * 100), octo.still_open(exp_oct))
    nov.finish([HERE / "tests/data/2026-11"], HERE / "tests/expected/2026-11.json")
    print("October:", json.dumps(exp_oct, indent=2))


if __name__ == "__main__":
    main()
