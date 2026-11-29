"""Derive the shipped (non-conforming) `harborx` from the reference in solution/harborx.

Each deviation is a set of exact text replacements; every `old` text must occur exactly
once in the reference file. Usage:

    python tools/make_buggy.py OUT_DIR              # all deviations (what the task ships)
    python tools/make_buggy.py OUT_DIR --only M4    # a single deviation
    python tools/make_buggy.py OUT_DIR --skip M4    # all but one
    python tools/make_buggy.py --list
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
REFERENCE = os.path.join(os.path.dirname(HERE), "solution", "harborx")

# name -> (rule, description, [(file, old, new), ...])
DEVIATIONS = {}


def dev(name, rule, description, *edits):
    DEVIATIONS[name] = (rule, description, list(edits))


# ----------------------------------------------------------------------------- order entry
dev("V1", "6.1(2)", "ids of accepted stop orders are not used up (can be reused)",
    ("exchange.py",
     """        self._arrivals += 1
        order.arrival = self._arrivals
        self.used_ids.add(order.id)
        self._events.append(ev.accepted(order.id))
        if order.is_stop:
            self._park(order)
        elif self.sessions.phase(order.symbol) == CALL:
            self._rest(order)
        else:
            self._execute(order)
""",
     """        self._arrivals += 1
        order.arrival = self._arrivals
        self._events.append(ev.accepted(order.id))
        if order.is_stop:
            self._park(order)
            return
        self.used_ids.add(order.id)
        if self.sessions.phase(order.symbol) == CALL:
            self._rest(order)
        else:
            self._execute(order)
"""))

dev("V2", "6.1(10-11)", "position_limit is checked before order_limit",
    ("risk.py",
     """        if order.tif in RESTING_TIFS and self._open_count[order.owner] >= limits.max_open_orders:
            return "order_limit"
        if self.breaches_position(order.owner, order.symbol, order.side, order.qty):
            return "position_limit"
        return None
""",
     """        if self.breaches_position(order.owner, order.symbol, order.side, order.qty):
            return "position_limit"
        if order.tif in RESTING_TIFS and self._open_count[order.owner] >= limits.max_open_orders:
            return "order_limit"
        return None
"""))

dev("V3", "6.1(5)", "stop_price is not checked against the tick size",
    ("validation.py",
     "            if order.stop_price <= 0 or order.stop_price % inst.tick:\n",
     "            if order.stop_price <= 0:\n"))

dev("V4", "13.1(4)", "an amended quantity is not checked against the lot size",
    ("validation.py",
     """        if not self._qty_ok(inst, qty):
            return None, None, "bad_qty"
""",
     """        if qty <= 0 or qty > inst.max_qty:
            return None, None, "bad_qty"
"""))

dev("V5", "6.1(9)", "a price exactly on the band edge is rejected",
    ("validation.py",
     "        return abs(price - ref) > inst.band\n",
     "        return abs(price - ref) >= inst.band\n"))

dev("V6", "6.1(13)", "a post-only order priced exactly at the opposite best is accepted",
    ("validation.py",
     "        return price >= best.price if side == BUY else price <= best.price\n",
     "        return price > best.price if side == BUY else price < best.price\n"))

dev("V7", "6.1(8)", "post-only orders are accepted during a call",
    ("validation.py",
     "        if phase == CALL and (order.kind == MARKET or order.tif in (IOC, FOK) or order.post_only):\n",
     "        if phase == CALL and (order.kind == MARKET or order.tif in (IOC, FOK)):\n"))

dev("V8", "6.1(12)/11.2", "a sell stop whose stop price equals the last price is accepted",
    ("validation.py",
     """            if last is not None and should_trigger(order.side, order.stop_price, last):
                return "stop_would_trigger"
""",
     """            if last is not None and (last >= order.stop_price if order.side == BUY else last < order.stop_price):
                return "stop_would_trigger"
"""),
    ("validation.py", "from .stops import should_trigger\n", ""))

# ----------------------------------------------------------------------------- matching
dev("M1", "9.1", "the STP mode of the resting order is used instead of the incoming order's",
    ("matching.py", "                mode = order.stp\n", "                mode = resting.stp\n"))

dev("M2", "8.2", "FOK under CI/CB counts the hidden reserve of orders ahead of the own order",
    ("matching.py",
     """                # the loop ends at the first own order; replenished slices queue up behind it
                got += sum(resting.displayed for resting in level.orders[:own[0]])
""",
     """                # the loop ends at the first own order of the level
                got += sum(resting.qty for resting in level.orders[:own[0]])
"""))

dev("M3", "8.2/8.1", "FOK market orders ignore the band cap when testing whether they can fill",
    ("matching.py",
     """    def fillable(self, book, order, limit, market):
        \"\"\"Quantity the matching loop would execute for `order` against the current book.\"\"\"
        cap = self.venue.band_cap(order) if market else None
        need = order.qty
""",
     """    def fillable(self, book, order, limit):
        \"\"\"Quantity the matching loop would execute for `order` against the current book.\"\"\"
        need = order.qty
"""),
    ("matching.py",
     """            if cap is not None and beyond_cap(order.side, level.price, cap):
                break
""", ""),
    ("exchange.py",
     "self.matcher.fillable(book, order, limit, market) < order.qty",
     "self.matcher.fillable(book, order, limit) < order.qty"))

dev("M4", "10.3", "a replenished iceberg keeps its place in the queue",
    ("book.py",
     """            order.displayed = min(order.display, order.qty)
            level.orders.remove(order)
            level.orders.append(order)
            level.visible += order.displayed
""",
     """            order.displayed = min(order.display, order.qty)
            level.visible += order.displayed
"""))

dev("M5", "8.1", "the band cap of a market order follows the last price during its own sweep",
    ("matching.py",
     """        side = book.opposite(order.side)
        cap = venue.band_cap(order) if market else None
        while order.qty > 0:
""",
     """        side = book.opposite(order.side)
        while order.qty > 0:
"""),
    ("matching.py",
     """            if cap is not None and beyond_cap(order.side, level.price, cap):
                return "band"
""",
     """            if market and beyond_cap(order.side, level.price, venue.band_cap(order)):
                return "band"
"""))

dev("M6", "13.2", "reducing an order's quantity loses its time priority",
    ("exchange.py",
     "        if new_price == order.price and new_qty <= order.qty:\n",
     "        # any change gives up the order's place in the queue\n"
     "        if new_price == order.price and new_qty == order.qty:\n"))

dev("M7", "13.3", "an amended order that loses priority is re-queued without matching",
    ("exchange.py",
     """        self._events.append(ev.amended(order.id, new_qty, new_price, "lost"))
        if self.sessions.phase(order.symbol) == CONTINUOUS:
            self._execute(order)
        else:
            self._rest(order)
""",
     """        self._events.append(ev.amended(order.id, new_qty, new_price, "lost"))
        self._rest(order)       # back of the queue at its new price
"""))

dev("M8", "11.4", "triggered stops are executed immediately, in the middle of the triggering order",
    ("exchange.py",
     "        self._triggered.extend(self.stops.collect_triggered(symbol, price))\n",
     """        for stop in self.stops.collect_triggered(symbol, price):
            self._activate(stop)
"""))

# ----------------------------------------------------------------------------- auctions, phases
dev("A1", "14.2(2)", "the signed instead of the absolute surplus is minimised",
    ("auction.py", "            abs(buy - sell),\n", "            buy - sell,\n"))

dev("A2", "14.2(4)", "the final tie-break picks the lowest instead of the highest price",
    ("auction.py", "            -price,\n", "            price,\n"))

dev("A3", "14.2", "auction volumes are computed from displayed quantities only",
    ("auction.py",
     "    return level.total\n",
     "    return level.visible\n"))

dev("A4", "5.4(5)", "the uncross price is evaluated against stops even when the call ends in `closed`",
    ("exchange.py",
     "        if target == CONTINUOUS and uncross_price is not None:\n",
     "        if uncross_price is not None:\n"))

dev("A6", "16.4", "the auction fee rate is hard-coded to the production value",
    ("fees.py",
     "from .config import FeeSchedule, FeeTier\n",
     "from .config import FeeSchedule, FeeTier\n\nAUCTION_BPS = 12        # flat rate charged to both sides of an auction trade\n"),
    ("fees.py",
     "        return bps_amount(notional, self.schedule.auction_bps)\n",
     "        return bps_amount(notional, AUCTION_BPS)\n"))

dev("A8", "5.4(1)", "a call that ends in `closed` is not uncrossed",
    ("exchange.py",
     """        if current == CALL:
            uncross_price = self._uncross(symbol)
""",
     """        if current == CALL and target == CONTINUOUS:
            uncross_price = self._uncross(symbol)
"""))

dev("A9", "5.4(2)", "parked DAY stops do not expire at the close",
    ("exchange.py",
     "        expiring = [o for o in self.open.values() if o.symbol == symbol and o.tif == DAY]\n",
     "        expiring = [o for o in self.books[symbol].all_orders() if o.tif == DAY]\n"))

dev("A10", "5.4(2)", "expiry cancellations are not emitted in acceptance order",
    ("exchange.py",
     "        expiring.sort(key=lambda o: o.arrival)\n", ""))

# ----------------------------------------------------------------------------- risk
dev("R1", "15.4", "an order canceled by self-trade prevention keeps counting as open",
    ("exchange.py",
     """        self._untrack(resting)
        resting.state = "done"
        self._events.append(ev.canceled(resting.id, "stp", resting.qty))
""",
     """        del self.open[resting.id]
        self.by_owner[resting.owner].pop(resting.id, None)
        resting.state = "done"
        self._events.append(ev.canceled(resting.id, "stp", resting.qty))
"""))

dev("R2", "15.4", "reducing an order by amendment does not reduce the owner's open quantity",
    ("exchange.py",
     """            before = order.qty
            book.side(order.side).resize(order, new_qty)
            self.risk.on_resize(order, before)
""",
     """            book.side(order.side).resize(order, new_qty)
"""),
    ("risk.py",
     """    def on_resize(self, order, old_qty: int) -> None:
        self._open_qty[(order.owner, order.symbol, order.side)] += order.qty - old_qty

""", ""))

dev("R3", "15.3", "parked stops are left out of the open quantities",
    ("risk.py",
     """        self._open_count[order.owner] += 1
        self._open_qty[(order.owner, order.symbol, order.side)] += order.qty
""",
     """        self._open_count[order.owner] += 1
        if order.state != "parked":         # a stop is no exposure until it triggers
            self._open_qty[(order.owner, order.symbol, order.side)] += order.qty
"""),
    ("risk.py",
     """        self._open_count[order.owner] -= 1
        self._open_qty[(order.owner, order.symbol, order.side)] -= order.qty
""",
     """        self._open_count[order.owner] -= 1
        if order.state != "parked":
            self._open_qty[(order.owner, order.symbol, order.side)] -= order.qty
"""))

dev("R4", "13.1(7)", "an amendment that increases the quantity is not checked against the position limit",
    ("validation.py",
     """        if qty > order.qty and venue.risk.breaches_position(order.owner, order.symbol, order.side, qty - order.qty):
            return None, None, "position_limit"
""", ""))

# ----------------------------------------------------------------------------- fees, accounts
dev("F1", "16.2", "the fee tier is taken from the volume including the trade being charged",
    ("exchange.py",
     """        maker_fee = self.fees.maker_fee(maker_acct.volume, notional)
        taker_fee = self.fees.taker_fee(taker_acct.volume, notional)
        self.ledger.add_volume(maker.owner, notional)
        self.ledger.add_volume(taker.owner, notional)
""",
     """        self.ledger.add_volume(maker.owner, notional)
        self.ledger.add_volume(taker.owner, notional)
        maker_fee = self.fees.maker_fee(maker_acct.volume, notional)
        taker_fee = self.fees.taker_fee(taker_acct.volume, notional)
"""))

dev("F2", "16.3", "fees are rounded half-to-even on a float instead of half away from zero",
    ("fees.py",
     """    \"\"\"numer / denom rounded to the nearest integer, halves up. Non-negative operands.\"\"\"
    return (2 * numer + denom) // (2 * denom)
""",
     """    \"\"\"numer / denom rounded to the nearest integer. Non-negative operands.\"\"\"
    return round(numer / denom)
"""))

dev("F4", "16.5", "auction trades do not count towards the owners' volume",
    ("exchange.py",
     """        fee = self.fees.auction_fee(notional)
        self.ledger.add_volume(buy.owner, notional)
        self.ledger.add_volume(sell.owner, notional)
""",
     """        fee = self.fees.auction_fee(notional)
"""))

# ----------------------------------------------------------------------------- market data, misc
dev("D1", "17.2", "a quote is only published when a best price changes, not when a size changes",
    ("marketdata.py",
     """        elif quote != self._quotes[symbol]:
            self._quotes[symbol] = quote
            out.append(ev.quote(symbol, *quote))
""",
     """        elif self._quotes[symbol] is None or (quote[0], quote[2]) != self._quotes[symbol]:
            self._quotes[symbol] = (quote[0], quote[2])     # publish when the best prices move
            out.append(ev.quote(symbol, *quote))
"""))

dev("D2", "17.2", "the indicative memory is not emptied when an instrument leaves the call phase",
    ("marketdata.py",
     """        if indicative is None:
            self._indicatives[symbol] = None
        elif indicative != self._indicatives[symbol]:
""",
     """        if indicative is not None and indicative != self._indicatives[symbol]:
"""))

dev("D3", "17.4", "day statistics are reset at the close instead of at the start of the next day",
    ("exchange.py",
     """        if current == CLOSED:
            self.stats[symbol].reset_day()
""",
     """        if target == CLOSED:
            self.stats[symbol].reset_day()
"""))

dev("D4", "17.5", "book depth shows the full quantity of icebergs instead of the displayed quantity",
    ("book.py",
     "        return [[level.price, level.visible, len(level.orders)] for level in self.side(side).levels()]\n",
     "        return [[level.price, level.total, len(level.orders)] for level in self.side(side).levels()]\n"))

dev("D5", "12.2", "parked stops are missing from the per-owner index, so a mass cancel skips them",
    ("exchange.py",
     """        order.state = "parked"
        self.stops.park(order)
        self._track(order)
""",
     """        order.state = "parked"
        self.stops.park(order)
        self.open[order.id] = order
        self.risk.on_open(order)
"""))

dev("S1", "17.4", "vwap is rounded to the nearest cent instead of rounded down",
    ("marketdata.py",
     "        return self.turnover // self.volume\n",
     "        return round(self.turnover / self.volume)\n"))

dev("C1", "12.1/5.3", "cancels are rejected while the instrument is closed or halted",
    ("exchange.py",
     """        self._withdraw(order)
        self._events.append(ev.canceled(order.id, "user", order.qty))
""",
     """        gate = entry_gate(self.sessions.phase(order.symbol))
        if gate:
            self._events.append(ev.rejected(cmd["id"], gate))
            return
        self._withdraw(order)
        self._events.append(ev.canceled(order.id, "user", order.qty))
"""),
    ("exchange.py",
     "from .session import CALL, CLOSED, CONTINUOUS, Sessions\n",
     "from .session import CALL, CLOSED, CONTINUOUS, Sessions, entry_gate\n"))


dev("P1", "5.2", "trading can resume from a halt without a call",
    ("session.py",
     "    (HALTED, CALL),\n",
     "    (HALTED, CALL),\n    (HALTED, CONTINUOUS),\n"))

dev("T1", "3.1", "an order without a tif is treated as a DAY order",
    ("model.py",
     '        tif=cmd.get("tif") or GTC,\n',
     '        tif=cmd.get("tif") or DAY,\n'))

dev("L1", "16.5", "rebates do not reduce the fees total of an account",
    ("accounts.py",
     "        acct.fees += fee\n",
     "        acct.fees += max(fee, 0)\n"))

# ----------------------------------------------------------------------------- snapshots
dev("SN1", "19.2", "a snapshot only keeps the ids of open orders, so used-up ids can be reused after a restore",
    ("snapshots.py", '        "used_ids": sorted(venue.used_ids),\n', ""),
    ("snapshots.py", '    venue.used_ids = set(data["used_ids"])\n', "    venue.used_ids = set(venue.open)\n"))

dev("SN2", "19.2", "a restore re-slices icebergs instead of restoring their displayed quantity",
    ("snapshots.py",
     """        for fields in orders:
            order = Order(**fields)
            venue.books[symbol].add(order)
            venue._track(order)
""",
     """        for fields in orders:
            venue._rest(Order(**fields))
"""))

dev("SN3", "19.2", "a snapshot lists resting orders in acceptance order, losing the queue order",
    ("snapshots.py",
     "        books[symbol] = [asdict(order) for order in book.all_orders()]\n",
     "        books[symbol] = [asdict(order) for order in sorted(book.all_orders(), key=lambda o: o.arrival)]\n"))

dev("SN4", "19.2/17.2", "the publication memories are not part of a snapshot",
    ("snapshots.py", '        "published": venue.board.state(),\n', ""),
    ("snapshots.py", '    venue.board.load(data["published"])\n', ""),
    ("marketdata.py",
     """
    def state(self) -> dict:
        return {"quotes": dict(self._quotes), "indicatives": dict(self._indicatives)}

    def load(self, state: dict) -> None:
        for symbol, quote in state["quotes"].items():
            self._quotes[symbol] = None if quote is None else tuple(quote)
        for symbol, indicative in state["indicatives"].items():
            self._indicatives[symbol] = None if indicative is None else tuple(indicative)
""", ""))

dev("SN5", "19.2/17.4", "a snapshot keeps the vwap instead of the day's exact turnover",
    ("marketdata.py",
     """        return [self.last, self.open, self.high, self.low, self.volume, self.trades, self.turnover]

    def load(self, state: list) -> None:
        self.last, self.open, self.high, self.low, self.volume, self.trades, self.turnover = state
""",
     """        return [self.last, self.open, self.high, self.low, self.volume, self.trades, self.vwap()]

    def load(self, state: list) -> None:
        self.last, self.open, self.high, self.low, self.volume, self.trades, vwap = state
        self.turnover = (vwap or 0) * self.volume
"""))

dev("SN6", "19.2/1.4", "the acceptance counter is not part of a snapshot",
    ("snapshots.py", '        "arrivals": venue._arrivals,\n', ""),
    ("snapshots.py", '    venue._arrivals = data["arrivals"]\n', ""))


dev("SN7", "19.2/11.3", "the stop-price index is not rebuilt by a restore, so restored stops never trigger",
    ("stops.py",
     """        for order in orders:
            self.park(order)
""",
     """        self._parked = {order.id: order for order in orders}
"""))

# ----------------------------------------------------------------------------- derived state (caches, indexes)
dev("K1", "14.2/8.2", "auction executions bypass the per-level totals, which then stay too high",
    ("exchange.py",
     "                    book.side(order.side).take(order, fill)\n",
     "                    order.qty -= fill\n"),
    ("book.py",
     """    def take(self, order: Order, qty: int) -> None:
        \"\"\"Execute `qty` of an order in an auction; its displayed slice is settled afterwards.\"\"\"
        level = self._levels[order.price]
        order.qty -= qty
        level.total -= qty
        self.version += 1

""", ""))

dev("K2", "11.3", "stops triggered by the same trade are queued by stop price instead of acceptance order",
    ("stops.py", "        hit.sort(key=lambda key: key[1])\n", ""))

dev("K4", "17.2", "an in-place reduction does not mark the book as changed, so its quote is published late",
    ("book.py",
     """        level.visible -= before - order.displayed
        self.version += 1
""",
     """        level.visible -= before - order.displayed
"""))


import more_bugs  # noqa: E402
more_bugs.register(dev)


def build(out_dir, names):
    """Write a copy of the reference package to out_dir/harborx with the named deviations applied."""
    target = os.path.join(out_dir, "harborx")
    if os.path.isdir(target):
        shutil.rmtree(target)
    os.makedirs(out_dir, exist_ok=True)
    shutil.copytree(REFERENCE, target, ignore=shutil.ignore_patterns("__pycache__"))
    reference = {}
    for name in names:
        for filename, old, new in DEVIATIONS[name][2]:
            path = os.path.join(target, filename)
            if filename not in reference:
                with open(os.path.join(REFERENCE, filename), encoding="utf-8") as handle:
                    reference[filename] = handle.read()
            if reference[filename].count(old) != 1:
                raise SystemExit("%s: anchor occurs %d times in reference %s" % (name, reference[filename].count(old), filename))
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
            if text.count(old) != 1:
                raise SystemExit("%s: anchor occurs %d times in %s after earlier edits" % (name, text.count(old), filename))
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text.replace(old, new))
    return target


def main(argv):
    if "--list" in argv:
        for name, (rule, description, edits) in DEVIATIONS.items():
            print("%-4s %-12s %s" % (name, rule, description))
        print(len(DEVIATIONS), "deviations")
        return 0
    out_dir = argv[0]
    names = list(DEVIATIONS)
    if "--only" in argv:
        names = argv[argv.index("--only") + 1].split(",")
    if "--skip" in argv:
        skip = argv[argv.index("--skip") + 1].split(",")
        names = [n for n in names if n not in skip]
    build(out_dir, names)
    print("wrote", os.path.join(out_dir, "harborx"), "with", len(names), "deviation(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
