"""A second correct solution, written differently from the oracle, to show the verifier accepts other approaches.

Differences: reads exports newest-first and keeps the first row seen; does the currency math with exact
fractions and its own half-away-from-zero rounding; parses ledger amounts by splitting on the decimal point.
"""

import argparse
import csv
import json
from datetime import date, datetime, timedelta
from fractions import Fraction
from pathlib import Path


def round_half_away(x):
    whole, rest = divmod(abs(x), 1)
    n = int(whole) + (1 if rest >= Fraction(1, 2) else 0)
    return n if x >= 0 else -n


def ledger_minor(text, currency, table):
    digits = table[currency.lower()]
    whole, _, frac = text.partition(".")
    return int(whole + frac.ljust(digits, "0")[:digits]) if digits else int(whole)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="/app/data")
    ap.add_argument("--out", default="/app/output/report.json")
    a = ap.parse_args()
    d = Path(a.data_dir)
    with open(d / "currencies.csv", newline="") as f:
        MINOR_DIGITS = {r["currency"]: int(r["minor_unit_digits"]) for r in csv.DictReader(f)}

    seen = {}
    for path in sorted((d / "exports").glob("*.csv"), reverse=True):
        with open(path, newline="") as f:
            for row in csv.DictReader(f):
                seen.setdefault(row["id"], row)

    payout_rows = {}
    charge, refund = {}, {}
    for r in seen.values():
        cur = r["currency"]
        usd = Fraction(int(r["amount"]), 10 ** MINOR_DIGITS[cur]) * Fraction(r["exchange_rate"]) * 100
        if r["payout_id"]:
            payout_rows.setdefault(r["payout_id"], []).append((r, round_half_away(usd)))
        if r["type"] == "charge":
            charge[r["order_id"]] = charge.get(r["order_id"], 0) + int(r["amount"])
        if r["type"] == "refund":
            refund[r["order_id"]] = refund.get(r["order_id"], 0) + -int(r["amount"])

    # The payout's date is the day of the 22:00 UTC cutoff after its latest transaction.
    payout_total = {}
    for pid, rows in payout_rows.items():
        latest = max(datetime.fromisoformat(r["created"].replace("Z", "+00:00")) for r, _ in rows)
        cutoff_day = (latest + timedelta(hours=2)).date()
        net = sum(gross - int(r["fee"]) for r, gross in rows)
        foreign = [(r["currency"], gross) for r, gross in rows if r["currency"] != "usd"]
        if cutoff_day < date(2026, 10, 20):
            fx = sum(round_half_away(Fraction(abs(g), 100)) for _, g in foreign)
        else:
            by_cur = {}
            for cur, g in foreign:
                by_cur[cur] = by_cur.get(cur, 0) + abs(g)
            fx = sum(round_half_away(Fraction(v, 100)) for v in by_cur.values())
        payout_total[pid] = net - fx

    with open(d / "bank_deposits.csv", newline="") as f:
        bank = {r["payout_id"]: int(r["amount_cents"]) for r in csv.DictReader(f)}
    payouts = []
    for pid, cents in payout_total.items():
        b = bank.get(pid)
        payouts.append({"payout_id": pid, "computed_cents": cents, "bank_cents": b,
                        "status": "missing_deposit" if b is None else ("match" if b == cents else "mismatch")})

    issues = []
    with open(d / "ledger.csv", newline="") as f:
        ledger = list(csv.DictReader(f))
    known = set()
    for o in ledger:
        oid = o["order_id"]
        known.add(oid)
        if oid not in charge:
            issues.append({"order_id": oid, "issue": "missing_payment"})
            continue
        if ledger_minor(o["total"], o["currency"], MINOR_DIGITS) != charge[oid]:
            issues.append({"order_id": oid, "issue": "amount_mismatch"})
        if ledger_minor(o["refunded"], o["currency"], MINOR_DIGITS) != refund.get(oid, 0):
            issues.append({"order_id": oid, "issue": "refund_mismatch"})
    issues += [{"order_id": oid, "issue": "unknown_order"} for oid in charge if oid not in known]

    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps({"payouts": payouts, "order_issues": issues}))


if __name__ == "__main__":
    main()
