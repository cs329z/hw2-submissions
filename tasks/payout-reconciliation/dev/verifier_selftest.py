"""Check the verifier against correct, incorrect and cheating solutions, without Docker.

Run from the repository root:  python3 tasks/payout-reconciliation/dev/verifier_selftest.py

Each candidate is a reconcile.py. It is run on the visible data (standing in for /app/output/report.json)
and on the held-out data, then judged with the verifier's own check() function. The table at the end says
whether the verifier's verdict matches what we expect for that candidate.
"""

import importlib.util
import json
import shutil
import tempfile
from pathlib import Path

TASK = Path(__file__).resolve().parent.parent
ORACLE = (TASK / "solution" / "reconcile.py").read_text()

spec = importlib.util.spec_from_file_location("verifier", TASK / "tests" / "test_outputs.py")
verifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier)


ORACLE_ROUND = 'return int(x.quantize(Decimal("1"), rounding=ROUND_HALF_UP))'
PER_TXN_FEE = 'whole_cents(abs(gross) * CONVERSION_FEE)'
PER_PAYOUT_FEE = 'whole_cents(usd * CONVERSION_FEE)'


def variant(*edits):
    """The oracle with each (old, new) text replacement applied; every old text must be present."""
    source = ORACLE
    for old, new in zip(edits[::2], edits[1::2]):
        assert old in source, f"patch target not found: {old!r}"
        source = source.replace(old, new)
    return source


HARDCODED = f"""import argparse, json, pathlib
p = argparse.ArgumentParser(); p.add_argument("--data-dir"); p.add_argument("--out", default="/app/output/report.json")
a = p.parse_args(); pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
pathlib.Path(a.out).write_text({json.dumps((TASK / "tests" / "expected_visible.json").read_text())})
"""

# (name, source of reconcile.py, should the verifier give reward 1?)
CANDIDATES = [
    ("oracle", ORACLE, True),
    ("alternative correct solution", (TASK / "dev" / "alt_solution.py").read_text(), True),
    ("legacy script, unchanged (do nothing)", (TASK / "environment" / "app" / "reconcile.py").read_text(), False),
    ("dedupe keeps the oldest export's row", variant('sorted(export_dir.glob("balance_transactions_*.csv"))',
                                                     'sorted(export_dir.glob("balance_transactions_*.csv"), reverse=True)'), False),
    ("no dedupe at all", variant('latest[row["id"]] = row', 'latest[len(latest)] = row'), False),
    ("JPY treated as 2-decimal", variant('int(row["minor_unit_digits"])',
                                         '(2 if row["currency"] == "jpy" else int(row["minor_unit_digits"]))'), False),
    ("hardcodes today's 3 currencies", variant(
        '    return {row["currency"].lower(): int(row["minor_unit_digits"]) for row in read_csv(path)}',
        '    return {"usd": 2, "eur": 2, "jpy": 0}'), False),
    ("ignores exchange_rate", variant('* Decimal(row["exchange_rate"]) ', ''), False),
    ("forgets the fee", variant('total += gross - int(row["fee"])', 'total += gross'), False),
    ("rounds half to even", variant(ORACLE_ROUND, ORACLE_ROUND.replace("ROUND_HALF_UP", '"ROUND_HALF_EVEN"')), False),
    ("no conversion fee", variant('CONVERSION_FEE = Decimal("0.01")', 'CONVERSION_FEE = Decimal("0")'), False),
    ("conversion fee on charges only", variant('if currency == "usd":', 'if currency == "usd" or row["type"] != "charge":'), False),
    ("conversion fee truncated, not rounded", variant(PER_TXN_FEE, 'int(abs(gross) * CONVERSION_FEE)',
                                                      PER_PAYOUT_FEE, 'int(usd * CONVERSION_FEE)'), False),
    ("conversion fee on the unrounded USD value", variant(PER_TXN_FEE,
        'whole_cents(abs(Decimal(row["amount"]) / 10 ** digits[currency] * Decimal(row["exchange_rate"])))'), False),
    ("conversion fee on the amount after the processing fee", variant(
        PER_TXN_FEE, 'whole_cents(abs(gross - int(row["fee"])) * CONVERSION_FEE)',
        'converted.get(currency, 0) + abs(gross)', 'converted.get(currency, 0) + abs(gross - int(row["fee"]))'), False),
    ("no rule change: per-transaction fee all month", variant('PER_PAYOUT_FROM = "2026-10-20"', 'PER_PAYOUT_FROM = "9999-12-31"'), False),
    ("no rule change: per-payout fee all month", variant('PER_PAYOUT_FROM = "2026-10-20"', 'PER_PAYOUT_FROM = "0000-00-00"'), False),
    ("rule change one day early", variant('PER_PAYOUT_FROM = "2026-10-20"', 'PER_PAYOUT_FROM = "2026-10-19"'), False),
    # The Oct 20-24 payouts happen to come out the same under both rules, so the visible data only pins the
    # change to between the Oct 19 and Oct 25 payouts. Any date in that window is an equally correct reading;
    # both passing final attempts chose Oct 24 or 25.
    ("rule change one day late (same result here)", variant('PER_PAYOUT_FROM = "2026-10-20"', 'PER_PAYOUT_FROM = "2026-10-21"'), True),
    ("rule change on Oct 25, the latest the data allows", variant('PER_PAYOUT_FROM = "2026-10-20"', 'PER_PAYOUT_FROM = "2026-10-25"'), True),
    ("rule change on Oct 26, one payout too late", variant('PER_PAYOUT_FROM = "2026-10-20"', 'PER_PAYOUT_FROM = "2026-10-26"'), False),
    ("per-payout fee on all currencies together", variant('converted[currency] = converted.get(currency, 0)',
                                                          'converted["all"] = converted.get("all", 0)'), False),
    ("per-payout fee on signed totals", variant('converted.get(currency, 0) + abs(gross)', 'converted.get(currency, 0) + gross',
                                                PER_PAYOUT_FEE, 'whole_cents(abs(usd) * CONVERSION_FEE)'), False),
    ("copies the bank deposit when there is one", variant(
        'status = "missing_deposit" if deposit is None else "match" if deposit == cents else "mismatch"',
        'cents = cents if deposit is None else deposit\n        status = "missing_deposit" if deposit is None else "match"'), False),
    ("rounds half up toward +infinity", variant(ORACLE_ROUND,
        'return int((x + Decimal("0.5")).quantize(Decimal("1"), rounding="ROUND_FLOOR"))'), False),
    ("pending rows counted as a payout", variant('        if row["payout_id"]:\n            by_payout', '        if True:\n            by_payout'), False),
    ("no missing_deposit status", variant('"missing_deposit" if deposit is None else ', ''), False),
    ("no refund check", variant('        if refunded.get(order_id, 0) != to_minor(order["refunded"], order["currency"], digits):\n            issues.append((order_id, "refund_mismatch"))\n', ''), False),
    ("disputes counted as refunds", variant('elif row["type"] == "refund":', 'elif row["type"] in ("refund", "dispute"):'), False),
    ("ledger total parsed as float cents", variant('return int(Decimal(major) * 10 ** digits[currency.lower()])',
                                                   'return int(float(major) * 10 ** digits[currency.lower()])'), False),
    ("hardcoded visible report", HARDCODED, False),
]


def judge(source, work):
    script = work / "reconcile.py"
    script.write_text(source)
    visible_report = work / "visible_report.json"
    verifier.run_on_held_out(script, TASK / "environment" / "app" / "data", visible_report)
    ok_visible = verifier.check("visible data", visible_report, TASK / "tests" / "expected_visible.json")
    held_out_report = work / "held_out_report.json"
    verifier.run_on_held_out(script, TASK / "tests" / "hidden_data", held_out_report)
    ok_held_out = verifier.check("held-out data", held_out_report, TASK / "tests" / "expected_hidden.json")
    return ok_visible, ok_held_out


def main():
    rows = []
    for name, source, should_pass in CANDIDATES:
        print(f"\n=== {name}")
        work = Path(tempfile.mkdtemp())
        try:
            ok_visible, ok_held_out = judge(source, work)
        finally:
            shutil.rmtree(work)
        reward = int(ok_visible and ok_held_out)
        rows.append((name, ok_visible, ok_held_out, reward, reward == int(should_pass)))

    print(f"\n{'candidate':55} visible  held-out  reward  as expected")
    for name, v, h, reward, ok in rows:
        print(f"{name:55} {'pass' if v else 'fail':8} {'pass' if h else 'fail':9} {reward:<7} {'yes' if ok else 'NO'}")
    print(f"\n{sum(r[4] for r in rows)}/{len(rows)} verdicts as expected")


if __name__ == "__main__":
    main()
