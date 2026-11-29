"""Oracle fixes for ledger-reconcile: the eight places where the code breaks SPEC.md.

Usage: python fixes.py /app [fix-name ...]   (default: apply every fix)

Each fix is a list of exact (file, old, new) replacements. A replacement must
match exactly once, so the oracle fails loudly if the starting code changes.
dev/check_variants.py also applies subsets of these fixes to check that the
verifier catches each bug on its own.
"""

import sys
from pathlib import Path

FIXES = {
    # Rule 1: test-mode events move no real money.
    "livemode": [
        (
            "ledger/events.py",
            '        if event["type"] in REVENUE_TYPES:\n',
            '        if event["livemode"] and event["type"] in REVENUE_TYPES:\n',
        ),
    ],
    # Rule 1: copies of one delivery share an event id. Several refund events
    # for the same charge are different events.
    "dedupe": [
        (
            "ledger/events.py",
            '        key = (event["type"], event["data"]["object"]["id"])\n',
            '        key = event["id"]\n',
        ),
    ],
    # Rule 1 and rule 6: a won dispute returns the withdrawn funds.
    "reinstated": [
        (
            "ledger/events.py",
            '    "charge.dispute.funds_withdrawn",\n}\n',
            '    "charge.dispute.funds_withdrawn",\n    "charge.dispute.funds_reinstated",\n}\n',
        ),
        (
            "ledger/report.py",
            '            totals["disputes"] += usd(obj["amount"], when.date())\n',
            '            totals["disputes"] += usd(obj["amount"], when.date())\n'
            '        elif kind == "charge.dispute.funds_reinstated":\n'
            '            totals["disputes"] -= usd(obj["amount"], when.date())\n',
        ),
    ],
    # Rule 2: the exponent depends on the currency (KWD has three decimals).
    "exponent": [
        (
            "ledger/money.py",
            'CENT = Decimal("0.01")\n',
            'CENT = Decimal("0.01")\n'
            'EXPONENT = {"usd": 2, "eur": 2, "gbp": 2, "cad": 2, "jpy": 0, "kwd": 3}\n',
        ),
        (
            "ledger/money.py",
            '    if currency == "jpy":  # yen has no minor unit\n'
            "        return Decimal(amount)\n"
            "    return Decimal(amount) / 100\n",
            "    return Decimal(amount).scaleb(-EXPONENT[currency])\n",
        ),
    ],
    # Rule 1: amount_refunded is cumulative, so an event refunds the difference.
    "refund_delta": [
        (
            "ledger/report.py",
            '            refunded = obj["amount_refunded"]\n',
            '            refunded = obj["amount_refunded"] - event["data"]["previous_attributes"]["amount_refunded"]\n',
        ),
    ],
    # Rule 4: refunds use the rate from the day the refunded charge was created.
    "refund_rate": [
        (
            "ledger/report.py",
            "            rate_date = when.date()  # the rate on the day the money moved\n",
            '            rate_date = _utc(obj["created"]).date()  # the original charge date\n',
        ),
    ],
    # Rule 4: with no rate on the date, use the most recent earlier rate, not the next one.
    "fx": [
        (
            "ledger/fx.py",
            "        i = bisect.bisect_left(dates, on_date)\n"
            "        if i == len(dates):\n"
            "            i -= 1\n",
            "        i = bisect.bisect_right(dates, on_date) - 1\n"
            "        if i < 0:\n"
            '            raise ValueError(f"no {currency} rate on or before {on_date}")\n',
        ),
    ],
    # Rule 5: round halves up. Decimal.quantize defaults to half-even.
    "rounding": [
        (
            "ledger/money.py",
            "from decimal import Decimal\n",
            "from decimal import ROUND_HALF_UP, Decimal\n",
        ),
        (
            "ledger/money.py",
            "    return usd.quantize(CENT)\n",
            "    return usd.quantize(CENT, rounding=ROUND_HALF_UP)\n",
        ),
    ],
}


def apply_replacements(app_dir, replacements, label):
    for rel, old, new in replacements:
        path = Path(app_dir) / rel
        text = path.read_text()
        if text.count(old) != 1:
            raise SystemExit(f"{label}: expected exactly one match in {rel} for {old!r}")
        path.write_text(text.replace(old, new))


def apply(app_dir, names=None):
    for name in names or FIXES:
        apply_replacements(app_dir, FIXES[name], name)


if __name__ == "__main__":
    apply(sys.argv[1], sys.argv[2:] or None)
    print("applied:", ", ".join(sys.argv[2:] or FIXES))
