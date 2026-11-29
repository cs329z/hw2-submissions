"""Wrong on purpose (greedy earliest date first). Otherwise identical to the reference solution: reconcile one month of the cash ledger with the bank statement.

Usage: python3 reconcile.py <month folder>
Reads ledger.csv, bank_statement.csv and prior_outstanding.json from the folder and
writes reconciliation.json there, following /app/POLICY.md and the notices in /app/docs/.
"""

import calendar
import csv
import json
import sys
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from itertools import combinations
from pathlib import Path

MAX_DEPOSIT_DAYS = 3  # a customer deposit posts 0-3 days after our entry
STALE_AFTER_DAYS = 60  # a check still open more than 60 days after it was written is stale
BANK_HOLIDAYS = {date(2026, 10, 12), date(2026, 11, 11), date(2026, 11, 26), date(2026, 12, 25)}
# Spruce's fee by payout date (docs/spruce_pricing_notice.txt), newest first.
CARD_FEE_RATES = [(date(2026, 11, 1), Decimal("0.0275")), (date.min, Decimal("0.0265"))]


def money(text):
    """'1,234.56' or '' -> Decimal; '' counts as zero."""
    return Decimal(str(text).replace(",", "")) if str(text).strip() else Decimal("0")


def next_business_day(d):
    d += timedelta(days=1)
    while d.weekday() >= 5 or d in BANK_HOLIDAYS:
        d += timedelta(days=1)
    return d


def card_fee(gross, payday):
    rate = next(rate for start, rate in CARD_FEE_RATES if payday >= start)
    return (gross * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def match_deposits(deposit_lines, deposits):
    """Match all bank deposit lines at once. For each line, list every combination of our
    same-day deposits posted 0-3 days earlier that adds up to it; then search for the one
    assignment that matches every line and uses each deposit at most once."""
    options = []
    for line in deposit_lines:
        window = [e for e in deposits if 0 <= (line["date"] - e["date"]).days <= MAX_DEPOSIT_DAYS]
        fits = []
        for day in sorted({e["date"] for e in window}):
            group = [e for e in window if e["date"] == day]
            for size in range(1, len(group) + 1):
                fits += [c for c in combinations(group, size) if sum(e["amount"] for e in c) == line["amount"]]
        options.append(fits)

    # Greedy: take the first combination that still fits (earliest ledger date first), never revisit it.
    chosen, used = [], set()
    for fits in options:
        {"fewest deposits first": lambda: fits.sort(key=len),
          "most deposits first": lambda: fits.sort(key=len, reverse=True),
          "earliest ledger date first": lambda: None,
          "latest ledger date first": lambda: fits.sort(key=lambda c: c[0]["date"], reverse=True)}["earliest ledger date first"]()
        combo = next((c for c in fits if not {e["id"] for e in c} & used), ())
        used |= {e["id"] for e in combo}
        chosen.append(combo)
    return chosen


def main(folder):
    folder = Path(folder)

    # Our books. Ledger convention: debit = money in, credit = money out.
    with open(folder / "ledger.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    opening = next(r for r in rows if r["description"] == "BALANCE FORWARD")
    book_opening = money(opening["debit"]) - money(opening["credit"])
    first_day = date.fromisoformat(opening["date"])
    month_end = first_day.replace(day=calendar.monthrange(first_day.year, first_day.month)[1])
    entries = [{"id": r["entry_id"], "date": date.fromisoformat(r["date"]), "ref": r["reference"],
                "desc": r["description"], "amount": money(r["debit"]) - money(r["credit"])}
               for r in rows if r is not opening]
    book_closing = book_opening + sum(e["amount"] for e in entries)

    # The bank. Bank convention: debit = money out, credit = money in.
    with open(folder / "bank_statement.csv", newline="") as f:
        lines = [{"id": r["Txn ID"], "date": datetime.strptime(r["Posting Date"], "%m/%d/%Y").date(),
                  "desc": r["Description"].upper(), "amount": money(r["Credit"]) - money(r["Debit"]),
                  "balance": money(r["Balance"])}
                 for r in csv.DictReader(f)]
    bank_closing = lines[-1]["balance"]

    # Items still open from last month: deposits are money in, checks money out.
    prior = json.loads((folder / "prior_outstanding.json").read_text())
    carried = [{"id": i["entry_id"], "date": date.fromisoformat(i["date"]), "ref": i["reference"],
                "desc": i["description"], "amount": sign * money(i["amount"])}
               for key, sign in (("deposits_in_transit", 1), ("outstanding_checks", -1))
               for i in prior[key]]

    # Duplicates first: a later entry identical in date, reference, description and amount.
    seen, duplicates, kept = set(), [], []
    for e in entries:
        key = (e["date"], e["ref"], e["desc"], e["amount"])
        (duplicates if key in seen else kept).append(e)
        seen.add(key)

    # Voids: a "VOID check" entry cancels the check with the same reference.
    voids = [e for e in kept if e["desc"].upper().startswith("VOID CHECK")]
    voided_refs = {e["ref"] for e in voids}
    open_items = [e for e in kept + carried if e not in voids and e["ref"] not in voided_refs]
    cards = [e for e in open_items if e["ref"].startswith("CARD-")]
    deposits = [e for e in open_items if e["amount"] > 0 and e not in cards]
    payments = [e for e in open_items if e["amount"] < 0]

    matched, unrecorded, mismatches, card_fees = set(), [], [], Decimal("0")

    # Card sales are paid out on the next business day; days with the same payday form one payout.
    payouts = {}
    for e in cards:
        payouts.setdefault(next_business_day(e["date"]), []).append(e)
    for line in lines:
        if line["desc"].startswith("SPRUCE PAYMENTS SETTLEMENT"):
            group = payouts.get(line["date"], [])
            gross = sum(e["amount"] for e in group)
            fee = card_fee(gross, line["date"])
            if group and gross - fee == line["amount"]:
                matched.update(e["id"] for e in group)
                card_fees += fee
            else:
                unrecorded.append(line)

    # Customer deposits: all bank deposit lines are matched together.
    deposit_lines = [l for l in lines if l["desc"].startswith(("DEPOSIT", "REMOTE DEPOSIT"))]
    for line, combo in zip(deposit_lines, match_deposits(deposit_lines, deposits)):
        if combo:
            matched.update(e["id"] for e in combo)
        else:
            unrecorded.append(line)

    # Everything else: bounced checks, then checks and ACH payments by reference (no dashes).
    for line in lines:
        if line["desc"].startswith(("SPRUCE PAYMENTS SETTLEMENT", "DEPOSIT", "REMOTE DEPOSIT")):
            continue
        if line["desc"].startswith("RETURNED ITEM"):
            unrecorded.append(line)
            continue
        words = set(line["desc"].replace("-", "").split())
        hit = next((e for e in payments if e["id"] not in matched
                    and e["ref"] and e["ref"].replace("-", "").upper() in words), None)
        if hit is None:
            unrecorded.append(line)
            continue
        matched.add(hit["id"])
        if hit["amount"] != line["amount"]:
            mismatches.append((hit, line))

    in_transit = [e for e in deposits + cards if e["id"] not in matched]
    still_open = [e for e in payments if e["id"] not in matched]
    stale = [e for e in still_open if (month_end - e["date"]).days > STALE_AFTER_DAYS]
    outstanding = [e for e in still_open if e not in stale]

    adjusted_bank = bank_closing + sum(e["amount"] for e in in_transit) + sum(e["amount"] for e in outstanding)
    adjusted_book = (book_closing + sum(l["amount"] for l in unrecorded)
                     - sum(e["amount"] for e in duplicates)
                     + sum(line["amount"] - e["amount"] for e, line in mismatches)
                     - card_fees
                     - sum(e["amount"] for e in stale))  # payments are negative: this adds them back

    def cents(d):
        return float(d.quantize(Decimal("0.01")))

    result = {
        "month": f"{first_day.year}-{first_day.month:02d}",
        "bank_closing_balance": cents(bank_closing),
        "book_closing_balance": cents(book_closing),
        "deposits_in_transit": sorted(e["id"] for e in in_transit),
        "outstanding_checks": sorted(e["id"] for e in outstanding),
        "stale_checks": sorted(e["id"] for e in stale),
        "unrecorded_bank_items": sorted(l["id"] for l in unrecorded),
        "duplicate_ledger_entries": sorted(e["id"] for e in duplicates),
        "amount_mismatches": [{"entry_id": e["id"], "txn_id": l["id"]} for e, l in mismatches],
        "card_fees": cents(card_fees),
        "adjusted_bank_balance": cents(adjusted_bank),
        "adjusted_book_balance": cents(adjusted_book),
        "difference": cents(adjusted_bank - adjusted_book),
    }
    (folder / "reconciliation.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
