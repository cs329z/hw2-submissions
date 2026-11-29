"""Hand-worked checks that tests/reference.py implements each rule of SPEC.md.

Run from the repository root:  uv run python -m unittest tasks/ledger-reconcile/dev/test_reference.py
"""

import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from reference import compute_report  # noqa: E402

RATES = (
    "date,currency,usd_per_unit\n"
    "2026-03-26,JPY,0.006725\n"
    "2026-03-27,EUR,1.1000\n"  # Friday
    "2026-03-30,EUR,1.2000\n"  # Monday
    "2026-04-02,EUR,1.3000\n"  # Thursday; Apr 3 is Good Friday
    "2026-03-02,KWD,3.2000\n"
)


def t(day, hour=12):
    return int(datetime(2026, *day, hour, tzinfo=timezone.utc).timestamp())


def charge(event_id, charge_id, amount, currency="usd", day=(3, 10), live=True):
    obj = {"id": charge_id, "object": "charge", "amount": amount, "amount_refunded": 0,
           "currency": currency, "created": t(day)}
    return {"id": event_id, "type": "charge.succeeded", "created": t(day), "livemode": live,
            "data": {"object": obj}}


def refund(event_id, charge_id, amount, before, after, day, charge_day=(3, 10), currency="usd"):
    obj = {"id": charge_id, "object": "charge", "amount": amount, "amount_refunded": after,
           "currency": currency, "created": t(charge_day)}
    return {"id": event_id, "type": "charge.refunded", "created": t(day), "livemode": True,
            "data": {"object": obj, "previous_attributes": {"amount_refunded": before}}}


def dispute(event_id, kind, amount, day):
    obj = {"id": "dp_1", "object": "dispute", "amount": amount, "currency": "usd", "charge": "ch_9"}
    return {"id": event_id, "type": f"charge.dispute.{kind}", "created": t(day), "livemode": True,
            "data": {"object": obj}}


def report(events):
    with tempfile.TemporaryDirectory() as tmp:
        export, rates = Path(tmp) / "e.jsonl", Path(tmp) / "r.csv"
        export.write_text("".join(json.dumps(e) + "\n" for e in events))
        rates.write_text(RATES)
        return compute_report(export, rates)


class ReferenceRules(unittest.TestCase):
    def test_live_events_once_each(self):
        c = charge("evt_1", "ch_1", 999)
        r = report([c, c, charge("evt_2", "ch_2", 999, live=False),
                    {"id": "evt_3", "type": "payout.paid", "created": t((3, 10)), "livemode": True,
                     "data": {"object": {"id": "po_1", "amount": 50000, "currency": "usd"}}}])
        self.assertEqual(r["2026-03"]["charge_count"], 1)
        self.assertEqual(r["2026-03"]["gross_usd"], "9.99")

    def test_each_partial_refund_counts_its_own_amount(self):
        r = report([
            charge("evt_1", "ch_1", 2000),
            refund("evt_2", "ch_1", 2000, 0, 500, (3, 12)),      # refunds 5.00
            refund("evt_3", "ch_1", 2000, 500, 1250, (3, 14)),   # refunds 7.50
            refund("evt_4", "ch_8", 3000, 1000, 3000, (3, 15)),  # 20.00; earlier 10.00 was last export
        ])
        self.assertEqual(r["2026-03"]["refunds_usd"], "32.50")
        self.assertEqual(r["2026-03"]["refund_count"], 3)

    def test_minor_units_follow_the_currency_exponent(self):
        r = report([charge("evt_1", "ch_1", 12500, "kwd", (3, 2)),  # 12.500 KWD * 3.2 = 40.00
                    charge("evt_2", "ch_2", 1999, "usd")])
        self.assertEqual(r["2026-03"]["gross_usd"], "59.99")

    def test_refund_uses_the_charge_date_rate(self):
        # Charged Fri Mar 27 (1.1), refunded Mon Mar 30 (1.2): the refund uses 1.1.
        r = report([charge("evt_1", "ch_1", 1000, "eur", (3, 27)),
                    refund("evt_2", "ch_1", 1000, 0, 1000, (3, 30), (3, 27), "eur")])
        self.assertEqual(r["2026-03"]["gross_usd"], "11.00")
        self.assertEqual(r["2026-03"]["refunds_usd"], "11.00")
        self.assertEqual(r["2026-03"]["net_usd"], "0.00")

    def test_missing_rate_uses_most_recent_earlier_date(self):
        r = report([charge("evt_1", "ch_1", 1000, "eur", (3, 28)),   # Sat -> Fri 1.1
                    charge("evt_2", "ch_2", 1000, "eur", (4, 3)),    # holiday -> Thu 1.3
                    charge("evt_3", "ch_3", 1000, "eur", (4, 5))])   # Sun after -> Thu 1.3
        self.assertEqual(r["2026-03"]["gross_usd"], "11.00")
        self.assertEqual(r["2026-04"]["gross_usd"], "26.00")

    def test_rounds_each_event_half_up(self):
        # 1000 JPY * 0.006725 = 6.725 exactly: 6.73 each (half-even gives 6.72).
        r = report([charge("evt_1", "ch_1", 1000, "jpy", (3, 26)),
                    charge("evt_2", "ch_2", 1000, "jpy", (3, 26))])
        self.assertEqual(r["2026-03"]["gross_usd"], "13.46")

    def test_dispute_reinstated_in_a_later_month(self):
        r = report([charge("evt_1", "ch_9", 4000),
                    dispute("evt_2", "funds_withdrawn", 4000, (3, 20)),
                    dispute("evt_3", "funds_reinstated", 4000, (4, 6))])
        self.assertEqual(r["2026-03"]["disputes_usd"], "40.00")
        self.assertEqual(r["2026-03"]["net_usd"], "0.00")
        self.assertEqual(r["2026-04"], {"gross_usd": "0.00", "refunds_usd": "0.00",
                                        "disputes_usd": "-40.00", "net_usd": "40.00",
                                        "charge_count": 0, "refund_count": 0})


if __name__ == "__main__":
    unittest.main()
