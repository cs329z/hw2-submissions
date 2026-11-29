"""Morning payout reconciliation. See RUNBOOK.md.

Written in 2025, when the shop only sold in USD.
"""

import argparse
import csv
import json
from pathlib import Path


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="/app/data")
    parser.add_argument("--out", default="/app/output/report.json")
    args = parser.parse_args()
    data = Path(args.data_dir)

    rows = []
    for export in sorted((data / "exports").glob("*.csv")):
        rows += read_csv(export)

    totals = {}
    for row in rows:
        net = int(row["amount"]) - int(row["fee"])
        totals[row["payout_id"]] = totals.get(row["payout_id"], 0) + net

    bank = {row["payout_id"]: int(row["amount_cents"]) for row in read_csv(data / "bank_deposits.csv")}
    payouts = []
    for payout_id, cents in sorted(totals.items()):
        deposit = bank.get(payout_id)
        payouts.append({"payout_id": payout_id, "computed_cents": cents, "bank_cents": deposit,
                        "status": "match" if deposit == cents else "mismatch"})

    ledger = {row["order_id"]: row for row in read_csv(data / "ledger.csv")}
    charges = {row["order_id"]: row for row in rows if row["type"] == "charge"}
    issues = []
    for order_id, order in ledger.items():
        if order_id not in charges:
            issues.append({"order_id": order_id, "issue": "missing_payment"})
        elif int(float(order["total"]) * 100) != int(charges[order_id]["amount"]):
            issues.append({"order_id": order_id, "issue": "amount_mismatch"})
    for order_id in charges:
        if order_id not in ledger:
            issues.append({"order_id": order_id, "issue": "unknown_order"})

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"payouts": payouts, "order_issues": issues}, indent=2))


if __name__ == "__main__":
    main()
