"""Unit tests for the exchange core.

Run from the repository root:  python -m unittest discover -s tests -v
"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from harborx import Exchange  # noqa: E402

CONFIG = {
    "instruments": [{"symbol": "ALFA", "tick": 5, "lot": 10, "max_qty": 1000, "band": 100, "ref_price": 1000}],
    "fees": {"tiers": [{"from": 0, "maker_bps": 10, "taker_bps": 30}], "auction_bps": 12},
    "limits": {"default": {"max_open_orders": 20, "max_position": 500}},
}


def new(oid, owner, side, qty, price=None, kind="limit", **extra):
    cmd = {"type": "new", "id": oid, "owner": owner, "symbol": "ALFA", "side": side, "kind": kind, "qty": qty}
    if price is not None:
        cmd["price"] = price
    cmd.update(extra)
    return cmd


def phase(to):
    return {"type": "phase", "symbol": "ALFA", "to": to}


def kinds(events):
    return [event["type"] for event in events]


def only(events, kind):
    return [event for event in events if event["type"] == kind]


class VenueCase(unittest.TestCase):
    def setUp(self):
        self.venue = Exchange(CONFIG)

    def send(self, command):
        return self.venue.process(command)

    def open_market(self):
        self.send(phase("call"))
        self.send(phase("continuous"))


class PhaseTests(VenueCase):
    def test_market_starts_closed(self):
        events = self.send(new("o1", "ann", "buy", 10, 1000))
        self.assertEqual(events, [{"type": "rejected", "id": "o1", "reason": "market_closed"}])

    def test_open_through_a_call(self):
        self.assertEqual(kinds(self.send(phase("call"))), ["phase", "indicative"])
        self.assertEqual(kinds(self.send(phase("continuous"))), ["uncross", "phase", "quote"])

    def test_cannot_open_without_a_call(self):
        events = self.send(phase("continuous"))
        self.assertEqual(events, [{"type": "rejected", "id": None, "reason": "bad_transition"}])


class MatchingTests(VenueCase):
    def setUp(self):
        super().setUp()
        self.open_market()

    def test_trade_at_the_resting_price_with_fees(self):
        self.send(new("s1", "ann", "sell", 10, 1000))
        events = self.send(new("b1", "bob", "buy", 10, 1010))
        self.assertEqual(only(events, "trade"), [{
            "type": "trade", "symbol": "ALFA", "price": 1000, "qty": 10, "maker": "s1", "taker": "b1",
            "maker_fee": 10, "taker_fee": 30}])

    def test_price_time_priority(self):
        self.send(new("s1", "ann", "sell", 10, 1000))
        self.send(new("s2", "cyd", "sell", 10, 1000))
        self.send(new("s3", "dee", "sell", 10, 995))
        events = self.send(new("b1", "bob", "buy", 30, 1000))
        self.assertEqual([t["maker"] for t in only(events, "trade")], ["s3", "s1", "s2"])

    def test_ioc_remainder_is_canceled(self):
        self.send(new("s1", "ann", "sell", 10, 1000))
        events = self.send(new("b1", "bob", "buy", 30, 1000, tif="IOC"))
        self.assertEqual(events[-2], {"type": "canceled", "id": "b1", "reason": "ioc", "remaining": 20})

    def test_fok_is_killed_when_it_cannot_fill(self):
        self.send(new("s1", "ann", "sell", 10, 1000))
        events = self.send(new("b1", "bob", "buy", 30, 1000, tif="FOK"))
        self.assertEqual(events, [{"type": "accepted", "id": "b1"},
                                  {"type": "canceled", "id": "b1", "reason": "fok", "remaining": 30}])

    def test_market_order_on_an_empty_book(self):
        events = self.send(new("m1", "bob", "buy", 10, kind="market", tif="IOC"))
        self.assertEqual(events[-1], {"type": "canceled", "id": "m1", "reason": "ioc", "remaining": 10})

    def test_own_resting_order_is_canceled_by_default(self):
        self.send(new("s1", "ann", "sell", 10, 1000))
        events = self.send(new("b1", "ann", "buy", 10, 1000, tif="IOC"))
        self.assertIn({"type": "canceled", "id": "s1", "reason": "stp", "remaining": 10}, events)
        self.assertEqual(only(events, "trade"), [])

    def test_iceberg_shows_only_its_peak_in_the_quote(self):
        events = self.send(new("i1", "ann", "sell", 60, 1000, display=20))
        self.assertEqual(events[-1], {"type": "quote", "symbol": "ALFA", "bid": None, "bid_qty": 0,
                                      "ask": 1000, "ask_qty": 20})

    def test_stop_is_parked_then_triggered(self):
        self.send(new("s1", "ann", "sell", 10, 1010))
        self.send(new("s2", "ann", "sell", 10, 1020))
        self.assertEqual(self.send(new("st", "bob", "buy", 10, kind="stop", stop_price=1010)),
                         [{"type": "accepted", "id": "st"}])
        events = self.send(new("b1", "cyd", "buy", 10, 1010))
        self.assertEqual(kinds(events), ["accepted", "trade", "triggered", "trade", "quote"])
        self.assertEqual(events[3]["taker"], "st")
        self.assertEqual(events[3]["price"], 1020)


class OrderTests(VenueCase):
    def setUp(self):
        super().setUp()
        self.open_market()

    def test_cancel(self):
        self.send(new("o1", "ann", "buy", 10, 990))
        events = self.send({"type": "cancel", "id": "o1"})
        self.assertEqual(events[0], {"type": "canceled", "id": "o1", "reason": "user", "remaining": 10})

    def test_cancel_unknown(self):
        self.assertEqual(self.send({"type": "cancel", "id": "zz"}),
                         [{"type": "rejected", "id": "zz", "reason": "unknown_order"}])

    def test_off_tick_price_is_rejected(self):
        self.assertEqual(self.send(new("o1", "ann", "buy", 10, 993)),
                         [{"type": "rejected", "id": "o1", "reason": "bad_price"}])

    def test_duplicate_id(self):
        self.send(new("o1", "ann", "buy", 10, 990))
        self.assertEqual(self.send(new("o1", "bob", "buy", 10, 990)),
                         [{"type": "rejected", "id": "o1", "reason": "duplicate_id"}])

    def test_position_limit(self):
        self.send(new("o1", "ann", "buy", 500, 990))
        self.assertEqual(self.send(new("o2", "ann", "buy", 10, 990)),
                         [{"type": "rejected", "id": "o2", "reason": "position_limit"}])

    def test_amend_price_moves_the_order(self):
        self.send(new("o1", "ann", "buy", 10, 990))
        events = self.send({"type": "amend", "id": "o1", "qty": None, "price": 995})
        self.assertEqual(events[0], {"type": "amended", "id": "o1", "qty": 10, "price": 995, "priority": "lost"})
        book = self.send({"type": "query", "what": "book", "symbol": "ALFA"})[0]
        self.assertEqual(book["bids"], [[995, 10, 1]])

    def test_amend_reduce_keeps_priority(self):
        self.send(new("o1", "ann", "buy", 30, 990))
        self.send(new("o2", "bob", "buy", 10, 990))
        events = self.send({"type": "amend", "id": "o1", "qty": 10, "price": None})
        self.assertEqual(events[0], {"type": "amended", "id": "o1", "qty": 10, "price": 990, "priority": "kept"})
        trades = only(self.send(new("s1", "cyd", "sell", 10, 990)), "trade")
        self.assertEqual(trades[0]["maker"], "o1")

    def test_quote_follows_the_size_at_the_best_price(self):
        self.send(new("o1", "ann", "buy", 10, 990))
        events = self.send(new("o2", "bob", "buy", 10, 990))
        self.assertEqual(events[-1], {"type": "quote", "symbol": "ALFA", "bid": 990, "bid_qty": 20,
                                      "ask": None, "ask_qty": 0})

    def test_parked_stop_counts_as_open_quantity(self):
        self.send(new("st", "ann", "buy", 10, kind="stop", stop_price=1010))
        account = self.send({"type": "query", "what": "account", "owner": "ann"})[0]
        self.assertEqual(account["open_orders"], 1)
        self.assertEqual(account["open_buy"], {"ALFA": 10})

    def test_mass_cancel(self):
        self.send(new("o1", "ann", "buy", 10, 990))
        self.send(new("o2", "ann", "sell", 10, 1010))
        self.send(new("o3", "bob", "buy", 10, 985))
        events = self.send({"type": "mass_cancel", "owner": "ann", "symbol": None})
        self.assertEqual([e["id"] for e in only(events, "canceled")], ["o1", "o2"])


class AuctionTests(VenueCase):
    def test_simple_uncross(self):
        self.send(phase("call"))
        self.send(new("b1", "ann", "buy", 10, 1000))
        events = self.send(new("s1", "bob", "sell", 10, 1000))
        self.assertEqual(events[-1], {"type": "indicative", "symbol": "ALFA", "price": 1000, "qty": 10})
        events = self.send(phase("continuous"))
        self.assertEqual(events[0], {"type": "auction_trade", "symbol": "ALFA", "price": 1000, "qty": 10,
                                     "buy": "b1", "sell": "s1", "buy_fee": 12, "sell_fee": 12})
        self.assertEqual(events[1], {"type": "uncross", "symbol": "ALFA", "price": 1000, "qty": 10})


class AccountTests(VenueCase):
    def setUp(self):
        super().setUp()
        self.open_market()
        self.send(new("s1", "ann", "sell", 10, 1000))
        self.send(new("b1", "bob", "buy", 10, 1000))
        self.send(new("s2", "ann", "sell", 10, 1010))
        self.send(new("b2", "bob", "buy", 10, 1010))

    def test_account_after_trades(self):
        account = self.send({"type": "query", "what": "account", "owner": "bob"})[0]
        self.assertEqual(account["positions"], {"ALFA": 20})
        self.assertEqual(account["volume"], 20100)
        self.assertEqual(account["fees"], 60)
        self.assertEqual(account["cash"], -20100 - 60)

    def test_day_statistics(self):
        stats = self.send({"type": "query", "what": "stats", "symbol": "ALFA"})[0]
        self.assertEqual(stats, {"type": "stats", "symbol": "ALFA", "last": 1010, "open": 1000, "high": 1010,
                                 "low": 1000, "volume": 20, "trades": 2, "vwap": 1005})


class SnapshotTests(VenueCase):
    def test_restored_venue_keeps_open_orders(self):
        self.open_market()
        self.send(new("o1", "ann", "buy", 10, 990))
        saved = json.loads(json.dumps(self.venue.snapshot()))
        restored = Exchange.restore(CONFIG, saved)
        events = restored.process({"type": "cancel", "id": "o1"})
        self.assertEqual(events[0], {"type": "canceled", "id": "o1", "reason": "user", "remaining": 10})


if __name__ == "__main__":
    unittest.main()
