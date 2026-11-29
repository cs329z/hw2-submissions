"""Morning payout reconciliation, following RUNBOOK.md (reference solution)."""

import argparse
import csv
import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def current_transactions(export_dir):
    # Files sort by date because the names are ISO dates; a later file overwrites an earlier row.
    latest = {}
    for export in sorted(export_dir.glob("balance_transactions_*.csv")):
        for row in read_csv(export):
            latest[row["id"]] = row
    return list(latest.values())


def minor_unit_digits(path):
    return {row["currency"].lower(): int(row["minor_unit_digits"]) for row in read_csv(path)}


def whole_cents(x):
    # ROUND_HALF_UP rounds halves away from zero (-2.5 -> -3), which is how Paystream rounds.
    return int(x.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


CONVERSION_FEE = Decimal("0.01")
# Found from the bank deposits: payouts dated before this day charge the 1% conversion fee per transaction;
# from this day on (unannounced), once per currency on the payout's total.
PER_PAYOUT_FROM = "2026-10-20"


def gross_usd_cents(row, digits):
    """The transaction's value in USD, rounded to a cent on its own."""
    major = Decimal(row["amount"]) / 10 ** digits[row["currency"].lower()]
    return whole_cents(major * Decimal(row["exchange_rate"]) * 100)


def payout_total(rows, digits):
    """What Paystream pays for one payout: USD values, minus processing fees, minus the conversion fee."""
    # A payout holds transactions up to 22:00 UTC on its day, so its latest transaction carries the payout's date.
    per_transaction = max(row["created"] for row in rows)[:10] < PER_PAYOUT_FROM
    total, converted = 0, {}
    for row in rows:
        gross = gross_usd_cents(row, digits)
        total += gross - int(row["fee"])
        currency = row["currency"].lower()
        if currency == "usd":
            continue
        if per_transaction:
            total -= whole_cents(abs(gross) * CONVERSION_FEE)
        else:
            converted[currency] = converted.get(currency, 0) + abs(gross)
    return total - sum(whole_cents(usd * CONVERSION_FEE) for usd in converted.values())


def to_minor(major, currency, digits):
    return int(Decimal(major) * 10 ** digits[currency.lower()])


def reconcile_payouts(txns, bank, digits):
    by_payout = {}
    for row in txns:
        if row["payout_id"]:
            by_payout.setdefault(row["payout_id"], []).append(row)
    payouts = []
    for payout_id, rows in sorted(by_payout.items()):
        cents = payout_total(rows, digits)
        deposit = bank.get(payout_id)
        status = "missing_deposit" if deposit is None else "match" if deposit == cents else "mismatch"
        payouts.append({"payout_id": payout_id, "computed_cents": cents, "bank_cents": deposit, "status": status})
    return payouts


def order_issues(txns, ledger, digits):
    charged, refunded = {}, {}
    for row in txns:
        if row["type"] == "charge":
            charged[row["order_id"]] = charged.get(row["order_id"], 0) + int(row["amount"])
        elif row["type"] == "refund":
            refunded[row["order_id"]] = refunded.get(row["order_id"], 0) - int(row["amount"])

    issues = []
    for order_id, order in ledger.items():
        if order_id not in charged:
            issues.append((order_id, "missing_payment"))
            continue
        if charged[order_id] != to_minor(order["total"], order["currency"], digits):
            issues.append((order_id, "amount_mismatch"))
        if refunded.get(order_id, 0) != to_minor(order["refunded"], order["currency"], digits):
            issues.append((order_id, "refund_mismatch"))
    issues += [(order_id, "unknown_order") for order_id in charged if order_id not in ledger]
    return [{"order_id": o, "issue": i} for o, i in sorted(issues)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="/app/data")
    parser.add_argument("--out", default="/app/output/report.json")
    args = parser.parse_args()
    data = Path(args.data_dir)

    digits = minor_unit_digits(data / "currencies.csv")
    txns = current_transactions(data / "exports")
    bank = {row["payout_id"]: int(row["amount_cents"]) for row in read_csv(data / "bank_deposits.csv")}
    ledger = {row["order_id"]: row for row in read_csv(data / "ledger.csv")}
    report = {"payouts": reconcile_payouts(txns, bank, digits), "order_issues": order_issues(txns, ledger, digits)}

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
