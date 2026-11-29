"""Near-miss solutions: plausible but wrong ways of "fixing" the code or re-implementing a rule.

Each variant is the conforming reference with one subtle misreading of the rulebook that is
NOT among the planted deviations. The verifier must reject every one of them; this guards
against a suite that only recognises the planted bugs.

usage: python tools/near_miss.py [--jobs N]
"""
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check_deviations                                   # noqa: E402
import make_buggy                                         # noqa: E402

NEAR = {}


def near(name, description, *edits):
    NEAR[name] = (description, list(edits))


near("stops-before-remainder", "stops activated after the sweep but before the remainder rests (11.4)",
     ("exchange.py",
      """        outcome = self.matcher.sweep(book, order, limit, market)
        if order.qty == 0:
            return
""",
      """        outcome = self.matcher.sweep(book, order, limit, market)
        self._activate_stops()
        if order.qty == 0:
            return
"""))

near("stops-depth-first", "stops triggered by an activated stop jump the queue (11.4)",
     ("exchange.py",
      "        self._triggered.extend(self.stops.collect_triggered(symbol, price))\n",
      "        self._triggered.extendleft(reversed(self.stops.collect_triggered(symbol, price)))\n"))

near("fok-ignores-stp", "FOK test counts the sender's own resting orders (8.2)",
     ("matching.py",
      """            if order.stp == "CR":
                got += sum(resting.qty for resting in level.orders if resting.owner != order.owner)
            elif not own:
""",
      """            if not own or True:
"""))

near("fok-cr-stops-at-own", "FOK test treats CR like CI: stops at the first own order (8.2/9.1)",
     ("matching.py",
      """            if order.stp == "CR":
                got += sum(resting.qty for resting in level.orders if resting.owner != order.owner)
            elif not own:
""",
      """            if not own:
"""))

near("quote-memory-kept", "quote memory not emptied when leaving continuous (17.2)",
     ("marketdata.py",
      """        if quote is None:
            self._quotes[symbol] = None
        elif quote != self._quotes[symbol]:
""",
      """        if quote is not None and quote != self._quotes[symbol]:
"""))

near("open-from-continuous-only", "the day's open is only set by continuous trades (17.4/14.7)",
     ("exchange.py",
      """        self.stats[symbol].on_trade(price, qty)
        self._events.append(ev.auction_trade(symbol, price, qty, buy.id, sell.id, fee, fee))
""",
      """        was_open = self.stats[symbol].open
        self.stats[symbol].on_trade(price, qty)
        self.stats[symbol].open = was_open
        self._events.append(ev.auction_trade(symbol, price, qty, buy.id, sell.id, fee, fee))
"""))

near("tier-boundary-exclusive", "a tier applies only above its threshold (16.2)",
     ("fees.py", "            if tier.start <= volume:\n", "            if tier.start < volume:\n"))

near("stop-cap-at-trigger", "band cap of a stop fixed when it triggers, not when it is activated (11.4)",
     ("exchange.py",
      "        self._triggered.extend(self.stops.collect_triggered(symbol, price))\n",
      """        for stop in self.stops.collect_triggered(symbol, price):
            stop.cap_ref = price
            self._triggered.append(stop)
"""),
     ("exchange.py",
      """        inst = self.config.instruments[order.symbol]
        ref = self.reference_price(order.symbol)
""",
      """        inst = self.config.instruments[order.symbol]
        ref = getattr(order, "cap_ref", None) or self.reference_price(order.symbol)
"""))

near("reslice-all-icebergs", "every iceberg is re-sliced after an uncross, not only those that traded (14.4)",
     ("exchange.py",
      """            for order in buys[i:i + 1] + sells[j:j + 1]:
                if order.id in traded:
                    book.side(order.side).reslice(order)
""",
      """            for order in book.all_orders():
                book.side(order.side).reslice(order)
"""))

near("amend-takes-displayed-first", "a reduction is taken from the displayed quantity first (13.2)",
     ("book.py",
      """        order.qty = qty
        order.displayed = min(order.displayed, qty)
        level.visible -= before - order.displayed
""",
      """        cut = order.qty - qty
        order.qty = qty
        order.displayed = order.displayed - cut if order.displayed > cut else min(order.displayed, qty)
        level.visible -= before - order.displayed
"""))

near("duplicate-after-phase", "duplicate_id is checked after the phase (6.1)",
     ("validation.py",
      """        if order.id in venue.used_ids:
            return "duplicate_id"
        phase = venue.sessions.phase(order.symbol)
        gate = entry_gate(phase)
        if gate:
            return gate
""",
      """        phase = venue.sessions.phase(order.symbol)
        gate = entry_gate(phase)
        if gate:
            return gate
        if order.id in venue.used_ids:
            return "duplicate_id"
"""))

near("open-qty-displayed-only", "the position limit counts only the displayed part of resting icebergs (15.3)",
     ("risk.py",
      """        if side == BUY:
            worst = position + self._open_qty[(owner, symbol, BUY)] + qty
        else:
            worst = -position + self._open_qty[(owner, symbol, SELL)] + qty
""",
      """        shown = sum(o.displayed if o.state == "resting" else o.qty for o in self.open_view.values()
                    if o.owner == owner and o.symbol == symbol and o.side == side)
        worst = (position if side == BUY else -position) + shown + qty
"""),
     ("exchange.py",
      "        self.risk = RiskManager(self.config, self.ledger)\n",
      "        self.risk = RiskManager(self.config, self.ledger)\n        self.risk.open_view = self.open = {}\n"),
     ("exchange.py",
      "        self.open = {}                  # id -> Order for every open order (resting or parked)\n", ""))

near("uncross-never-triggers", "the uncross price is never evaluated against parked stops (5.4)",
     ("exchange.py",
      """        self._events.append(ev.phase(symbol, target))
        if target == CONTINUOUS and uncross_price is not None:
            self._triggered.extend(self.stops.collect_triggered(symbol, uncross_price))
""",
      """        self._events.append(ev.phase(symbol, target))
"""))

near("expiry-on-halt", "DAY orders also expire when the instrument is halted (5.4)",
     ("exchange.py",
      "        if target == CLOSED:\n            self._expire_day_orders(symbol)\n",
      "        if target in (CLOSED, \"halted\"):\n            self._expire_day_orders(symbol)\n"))

near("snapshot-drops-volume", "account volume (fee tier) is not part of a snapshot (19.3)",
     ("accounts.py",
      "            acct.cash, acct.fees, acct.volume = saved[\"cash\"], saved[\"fees\"], saved[\"volume\"]\n",
      "            acct.cash, acct.fees = saved[\"cash\"], saved[\"fees\"]\n"))

near("snapshot-drops-last", "the last price is restored but not the day's high/low (19.3)",
     ("marketdata.py",
      "        self.last, self.open, self.high, self.low, self.volume, self.trades, self.turnover = state\n",
      "        self.last, self.open, _, _, self.volume, self.trades, self.turnover = state\n"
      "        self.high = self.low = self.last\n"))

near("indicative-lowest-surplus-then-lowest-price", "ties go to the price nearest the reference, then the lower one",
     ("auction.py", "            -price,\n", "            price,\n"))

near("fok-reason-ioc", "a FOK that cannot fill is canceled with reason ioc (8.2)",
     ("exchange.py",
      '            self._events.append(ev.canceled(order.id, "fok", order.qty))\n',
      '            self._events.append(ev.canceled(order.id, "ioc", order.qty))\n'))


near("stp-cancel-reports-displayed", "an iceberg canceled by STP reports only its displayed quantity (4)",
     ("exchange.py",
      '        self._events.append(ev.canceled(resting.id, "stp", resting.qty))\n',
      '        self._events.append(ev.canceled(resting.id, "stp", resting.displayed))\n'))

near("position-limit-inclusive", "an order that reaches the position limit exactly is rejected (15.3)",
     ("risk.py", "        return worst > limits.max_position\n", "        return worst >= limits.max_position\n"))

near("stop-check-uses-reference", "stop_would_trigger tested against the reference price when there is no last price (6.1)",
     ("validation.py",
      "            last = venue.stats[order.symbol].last\n",
      "            last = venue.reference_price(order.symbol)\n"))

near("stops-see-last-price-only", "stops evaluated once per order against the last price, not against every trade (11.3)",
     ("exchange.py",
      "        self._triggered.extend(self.stops.collect_triggered(symbol, price))\n",
      "        self._traded = symbol\n"),
     ("exchange.py",
      """        outcome = self.matcher.sweep(book, order, limit, market)
        if order.qty == 0:
            return
""",
      """        outcome = self.matcher.sweep(book, order, limit, market)
        if getattr(self, "_traded", None):
            self._triggered.extend(self.stops.collect_triggered(self._traded, self.stats[self._traded].last))
            self._traded = None
        if order.qty == 0:
            return
"""))

near("mass-cancel-by-instrument", "mass cancel goes instrument by instrument instead of in acceptance order (12.2)",
     ("exchange.py",
      "        victims.sort(key=lambda o: o.arrival)\n",
      "        victims.sort(key=lambda o: (self.symbols.index(o.symbol), o.arrival))\n"))

near("publish-before-activation", "market data published before stop activations as well as after (17.2/18.1)",
     ("exchange.py",
      "        self._activate_stops()\n        self._publish()\n        return events\n",
      "        self._publish()\n        self._activate_stops()\n        self._publish()\n        return events\n"))

near("uncross-by-time-only", "auction orders ranked by time only, ignoring price priority (14.3)",
     ("auction.py",
      "    return buys, sells\n",
      "    return sorted(buys, key=lambda o: o.arrival), sorted(sells, key=lambda o: o.arrival)\n"))

near("day-reset-after-halt", "day statistics also reset when trading resumes after a halt (17.4)",
     ("exchange.py",
      "        if current == CLOSED:\n            self.stats[symbol].reset_day()\n",
      "        if current in (CLOSED, \"halted\"):\n            self.stats[symbol].reset_day()\n"))

near("ioc-counts-for-order-limit", "the open-order limit is applied to IOC/FOK orders too (6.1)",
     ("risk.py",
      "        if order.tif in RESTING_TIFS and self._open_count[order.owner] >= limits.max_open_orders:\n",
      "        if self._open_count[order.owner] >= limits.max_open_orders:\n"))

near("refresh-full-peak", "a replenished slice is always the full peak, even beyond the remaining quantity (10.3)",
     ("book.py",
      """            order.displayed = min(order.display, order.qty)
            level.orders.remove(order)
""",
      """            order.displayed = order.display
            level.orders.remove(order)
"""))

# Behaviourally equivalent formulations: these must be ACCEPTED.
EQUIVALENT = {}


def equivalent(name, description, *edits):
    EQUIVALENT[name] = (description, list(edits))


equivalent("market-reason-from-book", "reason `band` decided by whether the opposite side is empty (same outcome as 8.4)",
     ("exchange.py",
      """            self._events.append(ev.canceled(order.id, "band" if outcome == "band" else "ioc", order.qty))
""",
      """            self._events.append(ev.canceled(order.id, "band" if market and self.books[order.symbol].opposite(order.side).best() else "ioc", order.qty))
"""))

equivalent("would-cross-on-any-amend", "post-only crossing test without the loses-priority condition (a continuous book is never crossed)",
     ("validation.py",
      "        if (order.post_only and loses_priority and phase == CONTINUOUS\n",
      "        if (order.post_only and phase == CONTINUOUS\n"))

def build(name):
    out = os.path.join(check_deviations.WORK, "NEAR-" + name)
    target = os.path.join(out, "harborx")
    if os.path.isdir(target):
        shutil.rmtree(target)
    os.makedirs(out, exist_ok=True)
    shutil.copytree(make_buggy.REFERENCE, target, ignore=shutil.ignore_patterns("__pycache__"))
    for filename, old, new in {**NEAR, **EQUIVALENT}[name][1]:
        path = os.path.join(target, filename)
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        if text.count(old) != 1:
            raise SystemExit("%s: anchor occurs %d times in %s" % (name, text.count(old), filename))
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text.replace(old, new))
    return check_deviations.run(out)


def main(argv):
    jobs = int(argv[argv.index("--jobs") + 1]) if "--jobs" in argv else 4
    names = list(NEAR) + list(EQUIVALENT)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        results = list(pool.map(build, names))
    ok = True
    for name, (code, failed, n_scen, logs_failed, n_logs) in zip(names, results):
        if name in NEAR:
            note = "" if code else "  <-- ACCEPTED (verifier too weak)"
            ok = ok and code != 0
        else:
            note = "  (equivalent: accepted)" if code == 0 else "  <-- REJECTED although equivalent"
            ok = ok and code == 0
        print("%-34s scen %2d  logs %3d/%d %s" % (name, len(failed), logs_failed, n_logs, note))
    print("OK: every near-miss is rejected, every equivalent formulation accepted" if ok else "PROBLEMS")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
