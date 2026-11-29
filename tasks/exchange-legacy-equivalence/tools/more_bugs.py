"""Deviations N01-N49 (added on top of make_buggy.DEVIATIONS); imported by make_buggy."""


def register(dev):
    # ------------------------------------------------------------- validation.py
    dev("N01", "6.1(4)", "an order of exactly max_qty is rejected",
        ("validation.py", "qty % inst.lot == 0 and qty <= inst.max_qty", "qty % inst.lot == 0 and qty < inst.max_qty"))
    dev("N02", "6.1(5)", "a limit price of 0 is not rejected as bad_price",
        ("validation.py", "            if order.price <= 0 or order.price % inst.tick:\n",
         "            if order.price < 0 or order.price % inst.tick:\n"))
    dev("N03", "6.1(6)", "stop orders with tif FOK are accepted",
        ("validation.py", "        if order.is_stop:\n            return order.tif in RESTING_TIFS\n",
         "        if order.is_stop:\n            return order.tif != IOC\n"))
    dev("N04", "6.1(7)", "an iceberg whose display equals its quantity is rejected",
        ("validation.py", "order.display > order.qty", "order.display >= order.qty"))
    dev("N05", "6.1(9)", "the price band is not checked for stop_limit orders",
        ("validation.py", "        if order.kind in (LIMIT, STOP_LIMIT) and self._outside_band(inst, order.price):\n",
         "        if order.kind == LIMIT and self._outside_band(inst, order.price):\n"))
    dev("N06", "13.1(6)", "an amendment is band-checked even when its price does not change",
        ("validation.py", "        if price != order.price and self._outside_band(inst, price):\n",
         "        if self._outside_band(inst, price):\n"))
    dev("N07", "13.1(2-3)", "the phase is checked before the parked-stop test for amendments",
        ("validation.py", """        if order.state == "parked":
            return None, None, "not_amendable"
        phase = venue.sessions.phase(order.symbol)
        gate = entry_gate(phase)
        if gate:
            return None, None, gate
""", """        phase = venue.sessions.phase(order.symbol)
        gate = entry_gate(phase)
        if gate:
            return None, None, gate
        if order.state == "parked":
            return None, None, "not_amendable"
"""))
    dev("N08", "13.1(8)", "the post-only test of an amendment uses the old price",
        ("validation.py", "                and self._crosses_book(order.symbol, order.side, price)):\n",
         "                and self._crosses_book(order.symbol, order.side, order.price + 0)):\n"))
    dev("N09", "6.1(2)", "duplicate ids are only detected among open orders",
        ("validation.py", "        if order.id in venue.used_ids:\n", "        if order.id in venue.open:\n"))
    dev("N10", "6.1(12)", "with no last price, stops are tested against the configured ref_price",
        ("validation.py", "            last = venue.stats[order.symbol].last\n",
         "            last = venue.reference_price(order.symbol)\n"))

    # ------------------------------------------------------------- risk.py / config.py
    dev("N11", "15.2", "the open-order limit allows one order too many",
        ("risk.py", "self._open_count[order.owner] >= limits.max_open_orders", "self._open_count[order.owner] > limits.max_open_orders"))
    dev("N12", "15.3", "the sell-side position test adds the position instead of subtracting it",
        ("risk.py", "            worst = -position + self._open_qty[(owner, symbol, SELL)] + qty\n",
         "            worst = position + self._open_qty[(owner, symbol, SELL)] + qty\n"))
    dev("N13", "15.1", "an owner's own limits only override max_open_orders",
        ("config.py", "        return self._owners.get(owner, self._default)\n",
         "        own = self._owners.get(owner)\n"
         "        return self._default if own is None else Limits(own.max_open_orders, self._default.max_position)\n"))

    # ------------------------------------------------------------- matching.py
    dev("N14", "8.3(2)", "a sell limit does not trade at a bid equal to its limit",
        ("matching.py", "    return level_price <= limit if side == BUY else level_price >= limit\n",
         "    return level_price <= limit if side == BUY else level_price > limit\n"))
    dev("N15", "8.1", "a market sell may not trade exactly at its band cap",
        ("matching.py", "    return level_price > cap if side == BUY else level_price < cap\n",
         "    return level_price > cap if side == BUY else level_price <= cap\n"))
    dev("N16", "10.2/8.3(5)", "a match takes the whole remaining quantity of an iceberg, not its displayed slice",
        ("matching.py", "            qty = min(order.qty, resting.displayed)\n", "            qty = min(order.qty, resting.qty)\n"))
    dev("N17", "9.1", "mode CB does not cancel the resting order",
        ("matching.py", '                if mode != "CI":\n', '                if mode == "CR":\n'))
    dev("N18", "8.2", "the FOK test of a limit order counts liquidity beyond its limit price",
        ("matching.py", """            if limit is not None and not crosses(order.side, limit, level.price):
                break
""", ""))

    # ------------------------------------------------------------- exchange.py
    dev("N19", "8/11.4", "an activated stop_limit executes as a market order",
        ("exchange.py", "        market = order.kind in (MARKET, STOP)\n", "        market = order.kind != \"limit\"\n"))
    dev("N20", "4/12.1", "a user cancel reports the displayed instead of the remaining quantity",
        ("exchange.py", 'ev.canceled(order.id, "user", order.qty)', 'ev.canceled(order.id, "user", order.displayed or order.qty if order.display else order.qty)'))
    dev("N21", "5.4(2)", "a halted instrument that closes does not expire its DAY orders",
        ("exchange.py", "        if target == CLOSED:\n            self._expire_day_orders(symbol)\n",
         "        if target == CLOSED and current != \"halted\":\n            self._expire_day_orders(symbol)\n"))
    dev("N22", "14.6", "no uncross event is emitted when there is no uncross price",
        ("exchange.py", "        self._events.append(ev.uncross(symbol, price, qty))\n",
         "        if price is not None:\n            self._events.append(ev.uncross(symbol, price, qty))\n"))
    dev("N23", "16.4", "the seller in an auction is not charged the auction fee",
        ("exchange.py", "        self.ledger.apply_fill(sell.owner, symbol, SELL, price, qty, fee)\n",
         "        self.ledger.apply_fill(sell.owner, symbol, SELL, price, qty, 0)\n"))
    dev("N24", "14.4", "an iceberg that traded in an uncross keeps its old displayed slice",
        ("exchange.py", "                    book.side(order.side).reslice(order)\n", "                    pass\n"))
    dev("N25", "16.6/15.2", "the account view counts only resting orders as open",
        ("exchange.py", "            owner, dict(acct.positions), acct.cash, acct.fees, acct.volume, self.risk.open_orders(owner),\n",
         "            owner, dict(acct.positions), acct.cash, acct.fees, acct.volume,\n"
         "            sum(1 for o in self.by_owner.get(owner, {}).values() if o.state == \"resting\"),\n"))
    dev("N26", "16.2", "the maker's fee tier is taken from the taker's volume",
        ("exchange.py", "        maker_fee = self.fees.maker_fee(maker_acct.volume, notional)\n",
         "        maker_fee = self.fees.maker_fee(taker_acct.volume, notional)\n"))
    dev("N27", "1.4/14.7", "auction trades do not set the last price",
        ("exchange.py", "        self.stats[symbol].on_trade(price, qty)\n        self._events.append(ev.auction_trade(",
         "        last = self.stats[symbol].last\n        self.stats[symbol].on_trade(price, qty)\n"
         "        self.stats[symbol].last = last\n        self._events.append(ev.auction_trade("))
    dev("N28", "16.5", "the maker's notional is not added to its volume",
        ("exchange.py", "        self.ledger.add_volume(maker.owner, notional)\n", ""))
    dev("N29", "15.4", "quantity executed in an uncross is not taken off the open quantity",
        ("exchange.py", "                    self.risk.on_fill(order, fill)\n", ""))
    dev("N30", "15.4", "quantity executed against a resting order is not taken off its owner's open quantity",
        ("exchange.py", "        self.risk.on_fill(resting, qty)\n        if gone:\n", "        if gone:\n"))
    dev("N31", "8.1", "the band cap of a market sell is one tick too tight",
        ("exchange.py", "        return ref + inst.band if order.side == BUY else ref - inst.band\n",
         "        return ref + inst.band if order.side == BUY else ref - inst.band + inst.tick\n"))

    # ------------------------------------------------------------- fees.py / accounts.py
    dev("N32", "16.2", "the first matching tier is used instead of the last",
        ("fees.py", "            if tier.start <= volume:\n                chosen = tier\n",
         "            if tier.start <= volume:\n                chosen = tier\n                break\n"))
    dev("N33", "16.3", "rebates are truncated instead of rounded",
        ("fees.py", "    return -round_half_up(notional * -bps, 10000)\n", "    return -((notional * -bps) // 10000)\n"))
    dev("N34", "16.5", "the buyer's fee is not deducted from cash",
        ("accounts.py", "        acct.cash -= fee\n", "        if side != BUY:\n            acct.cash -= fee\n"))
    dev("N35", "19.2", "a restore does not bring back the accounts' fee totals",
        ("accounts.py", '            acct.cash, acct.fees, acct.volume = saved["cash"], saved["fees"], saved["volume"]\n',
         '            acct.cash, acct.volume = saved["cash"], saved["volume"]\n'))

    # ------------------------------------------------------------- marketdata.py / book.py
    dev("N36", "17.4", "high and low are not reset when a new day starts",
        ("marketdata.py", "        self.high = None\n        self.low = None\n", ""),
        ("marketdata.py", "        self.last = None\n", "        self.last = None\n        self.high = None\n        self.low = None\n"))
    dev("N37", "17.4", "the day's turnover is not reset, so vwap mixes days",
        ("marketdata.py", "        self.trades = 0\n        self.turnover = 0\n", "        self.trades = 0\n"),
        ("marketdata.py", "        self.reset_day()\n", "        self.turnover = 0\n        self.reset_day()\n"))
    dev("N38", "17.2", "the indicative is republished only when its price changes",
        ("marketdata.py", "indicative != self._indicatives[symbol]:", "indicative[0] != (self._indicatives[symbol] or (None, 0))[0]:"))
    dev("N39", "17.1", "an empty side is quoted with size null instead of 0",
        ("book.py", "            bid.price if bid else None, bid.visible if bid else 0,\n",
         "            bid.price if bid else None, bid.visible if bid else None,\n"))
    dev("N40", "13.2", "a reduction of an iceberg is taken from its displayed slice first",
        ("book.py", "        order.qty = qty\n        order.displayed = min(order.displayed, qty)\n",
         "        cut = order.qty - qty\n        order.qty = qty\n"
         "        order.displayed = order.displayed - cut if order.displayed > cut else min(order.displayed, qty)\n"))
    dev("N41", "14.2/8.2", "a canceled order's quantity stays in its level's running total",
        ("book.py", "        level.visible -= order.displayed\n        level.total -= order.qty\n        self._drop_if_empty(level)\n",
         "        level.visible -= order.displayed\n        self._drop_if_empty(level)\n"))
    dev("N42", "14.2/8.2", "quantity executed in continuous trading stays in the level's running total",
        ("book.py", "        level.total -= qty\n        self.version += 1\n        if order.qty == 0:\n",
         "        self.version += 1\n        if order.qty == 0:\n"))
    dev("N43", "17.1", "re-slicing after an uncross does not update the level's displayed total",
        ("book.py", "        order.displayed = order.visible_slice()\n        level.visible += order.displayed - before\n",
         "        order.displayed = order.visible_slice()\n"))

    # ------------------------------------------------------------- stops.py / snapshots.py / session.py / model.py
    dev("N44", "11.2", "a sell stop does not trigger at a price equal to its stop price",
        ("stops.py", "            cut = bisect.bisect_left(sells, (price,))\n", "            cut = bisect.bisect_left(sells, (price + 1,))\n"))
    dev("N45", "17.5", "parked stops are listed by stop price instead of acceptance order",
        ("stops.py", "        return [order.id for order in self._parked.values() if order.symbol == symbol]\n",
         "        return [o.id for o in sorted((o for o in self._parked.values() if o.symbol == symbol), key=lambda o: o.stop_price)]\n"))
    dev("N46", "19.2", "a snapshot lists parked stops by id, so a restore loses their acceptance order",
        ("snapshots.py", '        "stops": [asdict(order) for order in venue.stops.orders()],\n',
         '        "stops": [asdict(order) for order in sorted(venue.stops.orders(), key=lambda o: o.id)],\n'))
    dev("N47", "5.2", "a call can be ended by a halt",
        ("session.py", "    (CALL, CONTINUOUS),\n", "    (CALL, CONTINUOUS),\n    (CALL, HALTED),\n"))
    dev("N48", "3.1", "the default self-trade prevention mode is CI",
        ("model.py", '        stp=cmd.get("stp") or "CR",\n', '        stp=cmd.get("stp") or "CI",\n'))
    dev("N49", "10.1", "an iceberg re-entering a book shows its full peak even when less remains",
        ("model.py", "        return min(self.display, self.qty)\n", "        return self.display\n"))
