#!/usr/bin/env python3
"""Month-end bank reconciliation (see RULES.md).

Usage:
    python3 reconcile.py --ledger ledger.csv --bank bank.csv --rates rates.csv \
        --holidays holidays.txt --out out.json

Written by the previous contractor, Oct 2026.
"""

import argparse
import csv
import json
import re
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

INV_PATTERN = re.compile(r"INV-\d{5}(?!\d)")
ONE_CENT = Decimal("0.01")
# Not in RULES.md; these are what finance told me on the phone.
MAX_WIRE_FEE = Decimal("25.00")   # "wires lose up to about $25 in fees"
WINDOW_BUSINESS_DAYS = 3          # "the bank posts within three working days"


# ----------------------------------------------------------------------------- parsing

def parse_amount(raw):
    """Parse a bank amount like '$1,234.56', '(1,234.56)', '-1234.56' or '12.00 CR'."""
    text = raw.strip()
    negative = False
    if text.endswith((" CR", " DR")):
        text = text[:-3]
    if text.startswith("(") and text.endswith(")"):
        negative = True
        text = text[1:-1]
    if text.startswith("-"):
        negative = True
        text = text[1:]
    value = Decimal(text.replace("$", "").replace(",", ""))
    return -value if negative else value


def parse_date(raw):
    raw = raw.strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d-%b-%Y"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            pass
    raise ValueError("bad date: " + raw)


def find_ref(text):
    m = INV_PATTERN.search(text or "")
    return m.group(0) if m else None


def load_rates(path):
    with open(path, newline="") as f:
        return {date.fromisoformat(r["date"]): Decimal(r["eur_usd"]) for r in csv.DictReader(f)}


def load_holidays(path):
    days = set()
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                days.add(line)
    return days


def load_ledger(path):
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            rows.append({
                "id": r["entry_id"],
                "date": date.fromisoformat(r["date"]),
                "amount": Decimal(r["amount"]),
                "currency": r["currency"],
                "ref": find_ref(r["memo"]),
            })
    return rows


def load_bank(path):
    rows, seen = [], set()
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["txn_id"] in seen:
                continue
            seen.add(r["txn_id"])
            rows.append({
                "id": r["txn_id"],
                "posted": parse_date(r["posted"]),
                "amount": parse_amount(r["amount"]),
                "desc": r["description"],
                "ref": find_ref(r["description"]),
            })
    return rows


# ----------------------------------------------------------------------------- calendar

class Calendar:
    def __init__(self, holidays):
        self.holidays = holidays

    def is_business_day(self, d):
        return d.weekday() < 5 and d not in self.holidays

    def business_days_between(self, start, end):
        """Signed number of business days from start to end."""
        step = 1 if end >= start else -1
        n, d = 0, start
        while d != end:
            d += timedelta(days=step)
            if self.is_business_day(d):
                n += step
        return n

    def in_window(self, ledger_date, posted):
        return abs(self.business_days_between(ledger_date, posted)) <= WINDOW_BUSINESS_DAYS


def same_amount(a, b):
    return abs(a - b) <= ONE_CENT


def to_usd(amount, rate):
    return (amount * rate).quantize(ONE_CENT, rounding=ROUND_HALF_UP)


# ----------------------------------------------------------------------------- matching

def reconcile(ledger, bank, rates, cal):
    matched = {}      # ledger id -> list of bank ids
    used = set()      # bank ids already matched

    usd_entries = sorted((e for e in ledger if e["currency"] == "USD"),
                         key=lambda e: (e["date"], e["id"]))

    # Step A: invoices paid in one or more installments carrying the invoice reference.
    for e in usd_entries:
        if not e["ref"]:
            continue
        group = [b for b in bank if b["id"] not in used and b["ref"] == e["ref"]]
        if group and same_amount(sum(b["amount"] for b in group), e["amount"]):
            matched[e["id"]] = sorted(b["id"] for b in group)
            used.update(b["id"] for b in group)

    # Step B: one-to-one matches.
    for e in usd_entries:
        if e["id"] in matched:
            continue
        for b in bank:
            if b["id"] in used:
                continue
            if same_amount(b["amount"], e["amount"]) and cal.in_window(e["date"], b["posted"]):
                matched[e["id"]] = [b["id"]]
                used.add(b["id"])
                break

    # Step C: international wires for EUR invoices; the bank deducts a fee of up to $30.
    # Give each invoice the cheapest wire, so the total fee is as small as possible.
    eur_entries = sorted((e for e in ledger if e["currency"] == "EUR"),
                         key=lambda e: (e["date"], e["id"]))
    for e in eur_entries:
        best = None
        for b in bank:
            if b["id"] in used or not b["desc"].startswith("INTL WIRE"):
                continue
            if not cal.in_window(e["date"], b["posted"]):
                continue
            usd = to_usd(e["amount"], rates[b["posted"]])
            if (usd < 0) != (b["amount"] < 0):
                continue
            fee = abs(usd) - abs(b["amount"])
            if Decimal(0) <= fee <= MAX_WIRE_FEE and (best is None or fee < best[0]):
                best = (fee, b["id"])
        if best:
            matched[e["id"]] = [best[1]]
            used.add(best[1])

    # Step D: whatever is left.
    return {
        "matches": [{"ledger_id": k, "bank_ids": matched[k]} for k in sorted(matched)],
        "unmatched_ledger": sorted(e["id"] for e in ledger if e["id"] not in matched),
        "unmatched_bank": sorted(b["id"] for b in bank if b["id"] not in used),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--ledger", required=True)
    p.add_argument("--bank", required=True)
    p.add_argument("--rates", required=True)
    p.add_argument("--holidays", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args()

    result = reconcile(load_ledger(a.ledger), load_bank(a.bank), load_rates(a.rates),
                       Calendar(load_holidays(a.holidays)))
    with open(a.out, "w") as f:
        json.dump(result, f, indent=2)


if __name__ == "__main__":
    main()
