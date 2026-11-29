"""Unit tests for the revenue pipeline. Run from /app with: python -m unittest"""

import json
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from ledger.events import load_events, revenue_events
from ledger.fx import RateTable, load_rates
from ledger.money import to_major_units
from ledger.report import build_report

MAR_10 = 1773144000  # 2026-03-10T12:00:00Z
MAR_12 = 1773316800  # 2026-03-12T12:00:00Z


def charge_event(event_id, charge_id, amount, currency="usd", created=MAR_10):
    charge = {"id": charge_id, "object": "charge", "amount": amount, "amount_refunded": 0,
              "refunded": False, "currency": currency, "customer": "cus_1", "created": created,
              "status": "succeeded"}
    return {"id": event_id, "object": "event", "type": "charge.succeeded", "created": created,
            "livemode": True, "data": {"object": charge}}


def refund_event(event_id, charge_id, amount, refunded_before, refunded_after, created):
    charge = {"id": charge_id, "object": "charge", "amount": amount,
              "amount_refunded": refunded_after, "refunded": refunded_after == amount,
              "currency": "usd", "customer": "cus_1", "created": MAR_10, "status": "succeeded"}
    return {"id": event_id, "object": "event", "type": "charge.refunded", "created": created,
            "livemode": True, "data": {"object": charge,
                                       "previous_attributes": {"amount_refunded": refunded_before}}}


class PipelineTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write_events(self, events):
        path = self.tmp / "events.jsonl"
        path.write_text("".join(json.dumps(e) + "\n" for e in events))
        return path


class EventTests(PipelineTestCase):
    def test_drops_redelivered_event(self):
        event = charge_event("evt_1", "ch_1", 1999)
        path = self.write_events([event, event])
        self.assertEqual(len(revenue_events(load_events(path))), 1)

    def test_ignores_non_revenue_events(self):
        payout = {"id": "evt_2", "object": "event", "type": "payout.paid", "created": MAR_10,
                  "livemode": True, "data": {"object": {"id": "po_1", "amount": 50000,
                                                        "currency": "usd"}}}
        path = self.write_events([charge_event("evt_1", "ch_1", 1999), payout])
        self.assertEqual([e["id"] for e in revenue_events(load_events(path))], ["evt_1"])


class MoneyTests(unittest.TestCase):
    def test_minor_units(self):
        self.assertEqual(to_major_units(1999, "usd"), Decimal("19.99"))
        self.assertEqual(to_major_units(1500, "jpy"), Decimal("1500"))


class FxTests(PipelineTestCase):
    def test_rate_on_published_date(self):
        path = self.tmp / "rates.csv"
        path.write_text("date,currency,usd_per_unit\n2026-03-09,EUR,1.0812\n2026-03-10,EUR,1.0820\n")
        table = RateTable(load_rates(path))
        self.assertEqual(table.usd_per_unit("eur", date(2026, 3, 10)), Decimal("1.0820"))
        self.assertEqual(table.usd_per_unit("usd", date(2026, 3, 14)), Decimal("1"))


class ReportTests(PipelineTestCase):
    def test_usd_month_totals(self):
        events = [
            charge_event("evt_1", "ch_1", 1000),
            charge_event("evt_2", "ch_2", 550),
            refund_event("evt_3", "ch_2", 550, 0, 550, MAR_12),
        ]
        rates = self.tmp / "rates.csv"
        rates.write_text("date,currency,usd_per_unit\n")
        report = build_report(revenue_events(events), RateTable(load_rates(rates)))
        self.assertEqual(report, {"2026-03": {
            "gross_usd": "15.50", "refunds_usd": "5.50", "disputes_usd": "0.00",
            "net_usd": "10.00", "charge_count": 2, "refund_count": 1,
        }})


if __name__ == "__main__":
    unittest.main()
