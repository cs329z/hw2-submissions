"""Generate the task's data: what the agent sees, plus held-out data and expected reports for the verifier.

Run from anywhere:  python3 tasks/payout-reconciliation/generator/generate.py

The generator first builds clean records (orders, transactions, payouts) in memory, computes the
expected report from those records, and only then writes them out the messy way a real processor
and shop would: overlapping export files, minor vs. major units, mixed currency codes.
The oracle and the agent have to recover the same answer from the messy files.
"""

import csv
import json
import random
import shutil
from datetime import datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

TASK = Path(__file__).resolve().parent.parent
# Currency table written to data/currencies.csv: ISO 4217 minor-unit digits and a base USD rate.
CURRENCIES = {"usd": (2, "1"), "eur": (2, "1.0832"), "gbp": (2, "1.2650"), "chf": (2, "1.1310"),
              "jpy": (0, "0.006712"), "krw": (0, "0.000721"), "kwd": (3, "3.2550"), "bhd": (3, "2.6525")}
DECIMALS = {code: digits for code, (digits, _) in CURRENCIES.items()}
BASE_RATE = {code: Decimal(rate) for code, (_, rate) in CURRENCIES.items()}
# Typical order size in major units: 5-250 for dollar-like currencies, 300-30,000 yen, 3,000-300,000 won, 1.5-80 dinar.
PRICE_RANGE = {"jpy": (300, 30000), "krw": (3000, 300000), "kwd": (1.5, 80), "bhd": (1.5, 80)}
DISPUTE_FEE = 1500
BANK_SHORTFALL = 2500
CONVERSION_RATE = Decimal("0.01")  # Paystream's 1% currency-conversion fee; not shown in the exports
# Unannounced change: for payouts dated before this day the 1% is charged per transaction; from this day on,
# once per currency on the payout's total (sum of the absolute USD values), rounded once.
PER_PAYOUT_FROM = datetime(2026, 10, 20, tzinfo=timezone.utc)
EXPORT_COLUMNS = ["id", "created", "type", "order_id", "currency", "amount", "exchange_rate", "fee", "payout_id"]


def whole_cents(x):
    return int(x.quantize(Decimal("1"), rounding=ROUND_HALF_UP))  # ROUND_HALF_UP rounds halves away from zero


def usd_cents(amount, currency, rate):
    major = Decimal(amount) / 10 ** DECIMALS[currency]
    return whole_cents(major * rate * 100)


def conversion_fee(gross_cents, currency):
    """1% of the transaction's USD value, rounded to a cent, on every non-USD transaction (refunds too)."""
    return 0 if currency == "usd" else whole_cents(abs(gross_cents) * CONVERSION_RATE)


def major_units(minor, currency):
    places = DECIMALS[currency]
    return f"{Decimal(minor) / 10 ** places:.{places}f}"


def build(seed, start, days, mix, shortfall):
    rng = random.Random(seed)
    hex_id = lambda prefix, n: prefix + "".join(rng.choice("0123456789abcdef") for _ in range(n))
    end = start + timedelta(days=days)

    def rate(currency):
        drift = Decimal(str(rng.uniform(-0.01, 0.01)))
        places = {"usd": "1", "jpy": "0.000001", "krw": "0.000001"}.get(currency, "0.0001")
        return (BASE_RATE[currency] * (1 + drift)).quantize(Decimal(places))

    def txn(created, kind, order, amount, fee):
        r = rate(order["currency"])
        return {"id": hex_id("txn_", 12), "created": created, "type": kind, "order_id": order["order_id"],
                "currency": order["currency"], "amount": amount, "rate": r, "fee": fee}

    orders, txns = [], []
    for n in range(days * 50):
        currency = rng.choices(list(mix), weights=list(mix.values()))[0]
        low, high = PRICE_RANGE.get(currency, (5, 250))
        total = rng.randint(int(low * 10 ** DECIMALS[currency]), int(high * 10 ** DECIMALS[currency]))
        created = start + timedelta(seconds=rng.randrange(days * 86400))
        order = {"order_id": f"ord_{10000 + n}", "created": created, "currency": currency,
                 "total": total, "refunded": 0}
        orders.append(order)
        charge = txn(created, "charge", order, total, 0)
        charge["fee"] = round(usd_cents(total, currency, charge["rate"]) * 0.029) + 30
        txns.append(charge)

    # Three EUR charges whose USD value is exactly half a cent past a whole cent, plus a full refund of the
    # first, so the runbook's rounding rule (halves away from zero, also for negatives) always matters.
    # With a 4-decimal rate r, amount * r is in 1/10,000 cents; it ends in .5 cents when
    # amount * r = 5,000 (mod 10,000), i.e. amount = 5,000 * r^-1 (mod 10,000).
    half_cent = [o for o in orders if o["currency"] == "eur"][:3]
    for order, r in zip(half_cent, (10831, 10847, 10793)):
        cents = 5000 * pow(r, -1, 10000) % 10000
        order["total"] = cents if cents >= 500 else cents + 10000
        charge = next(t for t in txns if t["order_id"] == order["order_id"])
        charge["amount"], charge["rate"] = order["total"], Decimal(r) / 10000
        charge["fee"] = round(usd_cents(order["total"], "eur", charge["rate"]) * 0.029) + 30
    first = half_cent[0]
    refund = txn(first["created"] + timedelta(hours=1), "refund", first, -first["total"], 0)
    refund["rate"] = next(t["rate"] for t in txns if t["order_id"] == first["order_id"])
    txns.append(refund)
    first["refunded"] = first["total"]
    others = [o for o in orders if o not in half_cent]

    def later(order, max_days):
        when = order["created"] + timedelta(seconds=rng.randrange(3600, max_days * 86400))
        return when if when < end else None

    refunded = rng.sample(others, len(others) // 12)
    for order in refunded:
        when = later(order, 3)
        if when:
            amount = order["total"] if rng.random() < 0.3 else rng.randint(1, order["total"] - 1)
            txns.append(txn(when, "refund", order, -amount, 0))
            order["refunded"] += amount
    for order in rng.sample([o for o in others if o not in refunded], max(2, days // 6)):
        when = later(order, 5)
        if when:
            txns.append(txn(when, "dispute", order, -order["total"], DISPUTE_FEE))

    # Discrepancies the report must find. Disjoint orders, at least two of each kind.
    has_refund = {t["order_id"] for t in txns if t["type"] == "refund"}
    pool = [o for o in others if o not in refunded]
    rng.shuffle(pool)
    k = max(2, days // 10)
    missing_payment, unknown_order, amount_mismatch = pool[:k], pool[k:2 * k], pool[2 * k:3 * k]
    refund_mismatch = rng.sample([o for o in others if o["order_id"] in has_refund], k)
    dropped = {o["order_id"] for o in missing_payment}
    txns = [t for t in txns if t["order_id"] not in dropped]
    for order in missing_payment:
        order["refunded"] = 0
    for order in amount_mismatch:
        order["ledger_total"] = order["total"] + rng.choice([-1, 1]) * rng.randint(1, order["total"] // 4)
    for order in refund_mismatch:
        order["ledger_refunded"] = 0
    ledger = [o for o in orders if o not in unknown_order]

    # Payout i holds transactions created in [cutoff(i-1), cutoff(i)), with cutoff(i) = day i at 22:00 UTC.
    cutoff = lambda i: start + timedelta(days=i, hours=22)
    payout_ids = [hex_id("po_", 10) for _ in range(days)]
    for t in txns:
        i = next((i for i in range(days) if t["created"] < cutoff(i)), None)
        t["payout_id"] = payout_ids[i] if i is not None else ""
        t["payout_day"] = start + timedelta(days=i) if i is not None else None

    totals, converted = {}, {}
    for t in txns:
        if t["payout_id"]:
            gross = usd_cents(t["amount"], t["currency"], t["rate"])
            net = gross - t["fee"]
            if t["payout_day"] < PER_PAYOUT_FROM:
                net -= conversion_fee(gross, t["currency"])
            elif t["currency"] != "usd":
                key = (t["payout_id"], t["currency"])
                converted[key] = converted.get(key, 0) + abs(gross)
            totals[t["payout_id"]] = totals.get(t["payout_id"], 0) + net
    for (payout_id, _), usd in converted.items():
        totals[payout_id] -= whole_cents(usd * CONVERSION_RATE)
    paid = [p for p in payout_ids if p in totals]
    bank = dict(totals)
    in_transit = paid[-1]
    del bank[in_transit]
    if shortfall:  # held-out days only: the visible days must all tie out (instruction.md says so)
        bank[rng.choice(paid[:-1])] -= BANK_SHORTFALL

    expected = {"payouts": [], "order_issues": []}
    for p in sorted(paid):
        status = "missing_deposit" if p not in bank else "match" if bank[p] == totals[p] else "mismatch"
        expected["payouts"].append({"payout_id": p, "computed_cents": totals[p],
                                    "bank_cents": bank.get(p), "status": status})
    issues = [(o["order_id"], "missing_payment") for o in missing_payment]
    issues += [(o["order_id"], "unknown_order") for o in unknown_order]
    issues += [(o["order_id"], "amount_mismatch") for o in amount_mismatch]
    issues += [(o["order_id"], "refund_mismatch") for o in refund_mismatch]
    expected["order_issues"] = [{"order_id": o, "issue": i} for o, i in sorted(issues)]
    return ledger, txns, bank, expected, start


def write(data_dir, ledger, txns, bank, start, days):
    if data_dir.exists():
        shutil.rmtree(data_dir)
    (data_dir / "exports").mkdir(parents=True)
    stamp = lambda dt: dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    with open(data_dir / "ledger.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["order_id", "created", "currency", "total", "refunded"])
        for o in sorted(ledger, key=lambda o: o["created"]):
            c = o["currency"]
            w.writerow([o["order_id"], stamp(o["created"]), c.upper(),
                        major_units(o.get("ledger_total", o["total"]), c),
                        major_units(o.get("ledger_refunded", o["refunded"]), c)])

    # Export for day i covers [day i - 2h, day i + 24h), so the last two hours of each day appear twice:
    # first as pending (no payout yet), then in the next day's export with its payout_id filled in.
    txns = sorted(txns, key=lambda t: t["created"])
    for i in range(days):
        lo, hi = start + timedelta(days=i, hours=-2), start + timedelta(days=i + 1)
        payout_cut = start + timedelta(days=i, hours=22)
        with open(data_dir / "exports" / f"balance_transactions_{(start + timedelta(days=i)):%Y-%m-%d}.csv",
                  "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(EXPORT_COLUMNS)
            for t in txns:
                if lo <= t["created"] < hi:
                    payout = t["payout_id"] if t["created"] < payout_cut else ""
                    w.writerow([t["id"], stamp(t["created"]), t["type"], t["order_id"], t["currency"],
                                t["amount"], t["rate"], t["fee"], payout])

    with open(data_dir / "currencies.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["currency", "minor_unit_digits"])
        for code, digits in DECIMALS.items():
            w.writerow([code, digits])

    with open(data_dir / "bank_deposits.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["payout_id", "amount_cents"])
        for p, cents in sorted(bank.items()):
            w.writerow([p, cents])


def save_json(path, obj):
    with open(path, "w", newline="\n") as f:
        json.dump(obj, f, indent=2)
        f.write("\n")


def main():
    # The held-out days also settle KWD (3 decimals) and KRW (0): currencies in the table that the visible
    # days never use. A script that follows the runbook reads the table; one that hardcodes today's
    # three currencies does not generalize.
    datasets = [  # (seed, first day, days, currency mix, short deposit?, data folder, expected-report file)
        (329, datetime(2026, 10, 1, tzinfo=timezone.utc), 30, {"usd": 6, "eur": 3, "jpy": 1}, False,
         TASK / "environment" / "app" / "data", TASK / "tests" / "expected_visible.json"),
        (2026, datetime(2026, 11, 2, tzinfo=timezone.utc), 12, {"usd": 5, "eur": 2, "jpy": 1, "kwd": 1, "krw": 1}, True,
         TASK / "tests" / "hidden_data", TASK / "tests" / "expected_hidden.json"),
    ]
    for seed, start, days, mix, shortfall, data_dir, expected_path in datasets:
        ledger, txns, bank, expected, start = build(seed, start, days, mix, shortfall)
        write(data_dir, ledger, txns, bank, start, days)
        save_json(expected_path, expected)
        kinds = {}
        for issue in expected["order_issues"]:
            kinds[issue["issue"]] = kinds.get(issue["issue"], 0) + 1
        statuses = {}
        for p in expected["payouts"]:
            statuses[p["status"]] = statuses.get(p["status"], 0) + 1
        print(f"{data_dir.name}: {len(ledger)} ledger rows, {len(txns)} transactions, "
              f"{len(expected['payouts'])} payouts {statuses}, issues {kinds}")


if __name__ == "__main__":
    main()
