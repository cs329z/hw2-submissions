#!/usr/bin/env python3
"""Reference implementation of the Northwind month-end reconciliation policy.

Usage: python3 reconcile.py <month_dir> <output_json>

Written only from /app/docs/reconciliation_policy.md and bank_export_format.md
(it does not share code with the data generator).
"""

from __future__ import annotations

import calendar
import csv
import os
import itertools
import json
import re
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

ZERO = Decimal("0")
REF_RE = re.compile(r"(INV|BILL)[ -]?(\d+)", re.IGNORECASE)
CHECK_RE = re.compile(r"^\s*(CHECK|CHK)", re.IGNORECASE)
PREAMBLE_LINES = 5
MAX_BATCH = 5


def load_holidays() -> set[date]:
    candidates = [os.environ.get("RECON_HOLIDAYS_FILE", ""), "/app/docs/bank_holidays.csv",
                  str(Path(__file__).resolve().parent / "docs" / "bank_holidays.csv")]
    for c in candidates:
        if c and Path(c).is_file():
            with open(c, newline="", encoding="utf-8") as f:
                return {date.fromisoformat(r["date"].strip()) for r in csv.DictReader(f)}
    raise SystemExit("bank_holidays.csv not found")


HOLIDAYS: set[date] = set()


def bank_amount(text: str) -> Decimal:
    t = text.strip().replace(",", "")
    if t.startswith("(") and t.endswith(")"):
        return -Decimal(t[1:-1])
    return Decimal(t)


def fmt(a: Decimal) -> str:
    return f"{a.quantize(Decimal('0.01')):f}"


def nth_bday_before(d: date, n: int) -> date:
    while n:
        d -= timedelta(days=1)
        if d.weekday() < 5 and d not in HOLIDAYS:
            n -= 1
    return d


def read_bank(month_dir: Path):
    txns: dict[str, dict] = {}
    closing = None
    pages = sorted(month_dir.glob("bank_export_p*.csv"),
                   key=lambda p: int(re.search(r"p(\d+)\.csv$", p.name).group(1)))
    for page in pages:
        lines = page.read_text(encoding="utf-8").splitlines()[PREAMBLE_LINES:]
        for row in csv.DictReader(lines):
            txn_id = (row["Txn ID"] or "").strip()
            if not txn_id:
                if row["Description"].strip().lower() == "closing balance":
                    closing = bank_amount(row["Amount"])
                continue
            if txn_id in txns:
                continue  # overlapping page
            txns[txn_id] = dict(
                id=txn_id,
                posted=datetime.strptime(row["Posted"].strip(), "%d/%m/%Y").date(),
                desc=row["Description"].strip(),
                amount=bank_amount(row["Amount"]),
            )
    if closing is None:
        raise SystemExit("no closing balance row in bank export")
    return list(txns.values()), closing


def read_ledger(path: Path) -> list[dict]:
    out = []
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            debit = Decimal(row["debit"]) if row["debit"].strip() else ZERO
            credit = Decimal(row["credit"]) if row["credit"].strip() else ZERO
            out.append(dict(
                id=row["entry_id"].strip(),
                date=date.fromisoformat(row["date"].strip()),
                type=row["type"].strip(),
                method=row["method"].strip(),
                reference=row["reference"].strip(),
                check_no=row["check_no"].strip(),
                amount=debit - credit,
            ))
    return out


def ref_key(text: str):
    m = REF_RE.search(text)
    return (m.group(1).upper(), int(m.group(2))) if m else None


def ref_keys(text: str) -> list:
    return [(m.group(1).upper(), int(m.group(2))) for m in REF_RE.finditer(text)]


def reconcile(month_dir: Path) -> dict:
    global HOLIDAYS
    HOLIDAYS = load_holidays()
    period = month_dir.name
    y, m = map(int, period.split("-"))
    start, end = date(y, m, 1), date(y, m, calendar.monthrange(y, m)[1])

    bank, bank_closing = read_bank(month_dir)
    ledger = read_ledger(month_dir / "ledger_cash.csv")
    prior = read_ledger(month_dir / "prior_outstanding.csv")

    opening = sum((e["amount"] for e in ledger if e["type"] == "opening_balance"), ZERO)
    in_period = [e for e in ledger if e["type"] != "opening_balance" and start <= e["date"] <= end]
    # voided checks and their void entries never reach the bank: drop them from the pool
    voided_nos = {e["check_no"] for e in in_period if e["type"] == "void"}
    pool = [e for e in in_period + prior
            if e["type"] != "void" and not (e["method"] == "check" and e["check_no"] in voided_nos)]
    book_closing = opening + sum((e["amount"] for e in in_period), ZERO)

    matched_bank: set[str] = set()
    matched_ledger: set[str] = set()
    matches, exceptions = [], []

    # Pass 1: reference
    by_ref = {}
    for e in pool:
        k = ref_key(e["reference"]) if e["reference"] else None
        if k:
            by_ref[k] = e
    for b in bank:
        keys = ref_keys(b["desc"])
        if not keys:
            continue
        entries = [by_ref.get(k) for k in dict.fromkeys(keys)]
        if any(e is None or e["id"] in matched_ledger for e in entries):
            continue
        if sum((e["amount"] for e in entries), ZERO) == b["amount"]:
            matches.append({"bank_txn_ids": [b["id"]], "ledger_entry_ids": sorted(e["id"] for e in entries)})
            matched_bank.add(b["id"])
            matched_ledger.update(e["id"] for e in entries)

    # Pass 2: checks
    by_check = {e["check_no"]: e for e in pool if e["check_no"]}
    for b in bank:
        if b["id"] in matched_bank or not CHECK_RE.match(b["desc"]):
            continue
        digits = re.search(r"\d+", b["desc"])
        e = by_check.get(str(int(digits.group()))) if digits else None
        if e is None or e["id"] in matched_ledger:
            continue
        if e["amount"] == b["amount"]:
            matches.append({"bank_txn_ids": [b["id"]], "ledger_entry_ids": [e["id"]]})
        else:
            exceptions.append({"bank_txn_id": b["id"], "ledger_entry_id": e["id"],
                               "bank_amount": fmt(b["amount"]), "ledger_amount": fmt(e["amount"])})
        matched_bank.add(b["id"])
        matched_ledger.add(e["id"])

    # Pass 3: lockbox deposits (subset sum over eligible receipts)
    for b in sorted(bank, key=lambda b: (b["posted"], b["id"])):
        if b["id"] in matched_bank or not b["desc"].upper().startswith("LOCKBOX DEPOSIT"):
            continue
        lo = nth_bday_before(b["posted"], 3)
        eligible = [e for e in pool
                    if e["method"] == "lockbox" and e["id"] not in matched_ledger
                    and lo <= e["date"] < b["posted"]]
        found = None
        for k in range(1, MAX_BATCH + 1):
            for combo in itertools.combinations(eligible, k):
                if sum((e["amount"] for e in combo), ZERO) == b["amount"]:
                    found = combo
                    break
            if found:
                break
        if found:
            matches.append({"bank_txn_ids": [b["id"]],
                            "ledger_entry_ids": sorted(e["id"] for e in found)})
            matched_bank.add(b["id"])
            matched_ledger.update(e["id"] for e in found)

    # Pass 4: leftovers
    bank_only = []
    for b in bank:
        if b["id"] in matched_bank:
            continue
        d = b["desc"].upper()
        if "RETURNED ITEM" in d:
            cat = "returned_item"
        elif "INTEREST" in d:
            cat = "interest"
        elif "FEE" in d or "SERVICE CHARGE" in d:
            cat = "fee"
        else:
            cat = "unclassified"
        bank_only.append({"bank_txn_id": b["id"], "category": cat, "amount": fmt(b["amount"])})

    open_items = [e for e in pool if e["id"] not in matched_ledger]
    dit = sorted(e["id"] for e in open_items if e["amount"] > 0)
    outp = sorted(e["id"] for e in open_items if e["amount"] < 0)

    adj_bank = bank_closing + sum((e["amount"] for e in open_items), ZERO)
    adj_book = (book_closing
                + sum((Decimal(x["amount"]) for x in bank_only), ZERO)
                + sum((Decimal(x["bank_amount"]) - Decimal(x["ledger_amount"]) for x in exceptions), ZERO))

    return {
        "period": period,
        "bank_closing_balance": fmt(bank_closing),
        "book_closing_balance": fmt(book_closing),
        "matches": matches,
        "exceptions": exceptions,
        "bank_only": bank_only,
        "deposits_in_transit": dit,
        "outstanding_payments": outp,
        "adjusted_bank_balance": fmt(adj_bank),
        "adjusted_book_balance": fmt(adj_book),
        "difference": fmt(adj_bank - adj_book),
    }


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("usage: reconcile.py <month_dir> <output_json>")
    month_dir = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2])
    result = reconcile(month_dir)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
