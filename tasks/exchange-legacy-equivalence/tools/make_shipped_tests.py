"""Derive the unit tests that ship in /app/tests from the corrected ones in solution/tests.

The shipped suite passes on the shipped (non-conforming) code. Three of its tests pin
behaviour that contradicts the rulebook - as tests written alongside a misunderstanding
do. The task statement says the rulebook wins over tests.

usage: python tools/make_shipped_tests.py OUT_FILE
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(os.path.dirname(HERE), "solution", "tests", "test_core.py")

PINS = [
    # M6 - rule 13.2
    ('''    def test_amend_reduce_keeps_priority(self):
        self.send(new("o1", "ann", "buy", 30, 990))
        self.send(new("o2", "bob", "buy", 10, 990))
        events = self.send({"type": "amend", "id": "o1", "qty": 10, "price": None})
        self.assertEqual(events[0], {"type": "amended", "id": "o1", "qty": 10, "price": 990, "priority": "kept"})
        trades = only(self.send(new("s1", "cyd", "sell", 10, 990)), "trade")
        self.assertEqual(trades[0]["maker"], "o1")
''',
     '''    def test_amend_requeues_the_order(self):
        # any amendment sends the order to the back of the queue at its price
        self.send(new("o1", "ann", "buy", 30, 990))
        self.send(new("o2", "bob", "buy", 10, 990))
        events = self.send({"type": "amend", "id": "o1", "qty": 10, "price": None})
        self.assertEqual(events[0], {"type": "amended", "id": "o1", "qty": 10, "price": 990, "priority": "lost"})
        trades = only(self.send(new("s1", "cyd", "sell", 10, 990)), "trade")
        self.assertEqual(trades[0]["maker"], "o2")
'''),
    # D1 - rule 17.2
    ('''    def test_quote_follows_the_size_at_the_best_price(self):
        self.send(new("o1", "ann", "buy", 10, 990))
        events = self.send(new("o2", "bob", "buy", 10, 990))
        self.assertEqual(events[-1], {"type": "quote", "symbol": "ALFA", "bid": 990, "bid_qty": 20,
                                      "ask": None, "ask_qty": 0})
''',
     '''    def test_no_quote_while_the_best_prices_stand(self):
        self.send(new("o1", "ann", "buy", 10, 990))
        events = self.send(new("o2", "bob", "buy", 10, 990))
        self.assertEqual(kinds(events), ["accepted"])
'''),
    # R3 - rule 15.3
    ('''    def test_parked_stop_counts_as_open_quantity(self):
        self.send(new("st", "ann", "buy", 10, kind="stop", stop_price=1010))
        account = self.send({"type": "query", "what": "account", "owner": "ann"})[0]
        self.assertEqual(account["open_orders"], 1)
        self.assertEqual(account["open_buy"], {"ALFA": 10})
''',
     '''    def test_parked_stop_is_an_open_order_but_no_exposure(self):
        self.send(new("st", "ann", "buy", 10, kind="stop", stop_price=1010))
        account = self.send({"type": "query", "what": "account", "owner": "ann"})[0]
        self.assertEqual(account["open_orders"], 1)
        self.assertEqual(account["open_buy"], {"ALFA": 0})
'''),
]


def main(out_file):
    with open(SOURCE, encoding="utf-8") as handle:
        text = handle.read()
    for good, pinned in PINS:
        if text.count(good) != 1:
            raise SystemExit("anchor not found exactly once: %s" % good.splitlines()[0])
        text = text.replace(good, pinned)
    os.makedirs(os.path.dirname(os.path.abspath(out_file)), exist_ok=True)
    with open(out_file, "w", encoding="utf-8") as handle:
        handle.write(text)
    print("wrote", out_file)


if __name__ == "__main__":
    main(sys.argv[1])
