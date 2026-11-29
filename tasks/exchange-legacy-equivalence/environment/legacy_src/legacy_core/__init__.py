"""Independent model of Rulebook v5.0, written straight from the rulebook text.

Deliberately naive: one flat list of open orders, everything recomputed by scanning,
fill-or-kill decided by running the matching loop on a deep copy. It shares no code and
no data structures with `harborx`. It is used to (1) cross-check the reference
implementation and (2) show that the verifier accepts a differently built solution.
"""
import copy


class Exchange:
    def __init__(self, config):
        self.cfg = config
        self.syms = [i["symbol"] for i in config["instruments"]]
        self.inst = {i["symbol"]: i for i in config["instruments"]}
        self.phase = {s: "closed" for s in self.syms}
        self.last = {s: None for s in self.syms}
        self.day = {s: self._new_day() for s in self.syms}
        self.open = []                  # open orders (resting or parked), dicts
        self.used = set()
        self.accts = {}
        self.stamp = 0                  # time-priority stamps
        self.n_accepted = 0
        self.queue = []                 # activation queue
        self.qmem = {s: None for s in self.syms}
        self.imem = {s: None for s in self.syms}
        self.out = []

    # ------------------------------------------------------------------ section 19
    KEEP = ("phase", "last", "day", "open", "accts", "stamp", "n_accepted", "qmem", "imem")

    def snapshot(self):
        state = {key: copy.deepcopy(getattr(self, key)) for key in self.KEEP}
        state["used"] = sorted(self.used)
        return state

    @classmethod
    def restore(cls, config, state):
        venue = cls(config)
        for key in cls.KEEP:
            setattr(venue, key, copy.deepcopy(state[key]))
        venue.used = set(state["used"])
        venue.imem = {s: (None if v is None else tuple(v)) for s, v in venue.imem.items()}
        return venue

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _new_day():
        return {"open": None, "high": None, "low": None, "volume": 0, "trades": 0, "notional": 0}

    def acct(self, owner):
        if owner not in self.accts:
            self.accts[owner] = {"pos": {s: 0 for s in self.syms}, "cash": 0, "fees": 0, "volume": 0}
        return self.accts[owner]

    def limits(self, owner):
        lim = self.cfg["limits"]
        return lim.get("owners", {}).get(owner, lim["default"])

    def ref(self, sym):
        return self.last[sym] if self.last[sym] is not None else self.inst[sym]["ref_price"]

    def resting(self, sym, side):
        rows = [o for o in self.open if not o["parked"] and o["sym"] == sym and o["side"] == side]
        rows.sort(key=lambda o: ((-o["price"] if side == "buy" else o["price"]), o["stamp"]))
        return rows

    def n_open(self, owner):
        return sum(1 for o in self.open if o["owner"] == owner)

    def open_qty(self, owner, sym, side):
        return sum(o["qty"] for o in self.open if o["owner"] == owner and o["sym"] == sym and o["side"] == side)

    def breaches(self, owner, sym, side, q):
        pos = self.acct(owner)["pos"][sym]
        if side == "buy":
            worst = pos + self.open_qty(owner, sym, "buy") + q
        else:
            worst = -pos + self.open_qty(owner, sym, "sell") + q
        return worst > self.limits(owner)["max_position"]

    def band_ok(self, sym, price):
        return abs(price - self.ref(sym)) <= self.inst[sym]["band"]

    def crosses_best(self, sym, side, price):
        opp = self.resting(sym, "sell" if side == "buy" else "buy")
        if not opp:
            return False
        return price >= opp[0]["price"] if side == "buy" else price <= opp[0]["price"]

    @staticmethod
    def triggers(side, stop, p):
        return p >= stop if side == "buy" else p <= stop

    def emit(self, **event):
        self.out.append(event)

    def join_book(self, o):
        self.stamp += 1
        o["stamp"] = self.stamp
        o["parked"] = False
        o["shown"] = o["qty"] if o["peak"] is None else min(o["peak"], o["qty"])
        self.open.append(o)

    # ------------------------------------------------------------------ entry point
    def process(self, cmd):
        if cmd["type"] == "query":
            return [self.query(cmd)]
        self.out = []
        getattr(self, "do_" + cmd["type"])(cmd)
        while self.queue:                                   # 11.4
            stop = self.queue.pop(0)
            self.emit(type="triggered", id=stop["id"])
            self.execute(stop, as_market=(stop["kind"] == "stop"))
        self.publish()
        return self.out

    # ------------------------------------------------------------------ new (section 6)
    def do_new(self, c):
        kind, side, qty = c["kind"], c["side"], c["qty"]
        tif = c.get("tif") or "GTC"
        post = bool(c.get("post_only"))
        peak = c.get("display")
        sym = c["symbol"]

        def reject(reason):
            self.emit(type="rejected", id=c["id"], reason=reason)

        if sym not in self.inst:
            return reject("unknown_symbol")
        if c["id"] in self.used:
            return reject("duplicate_id")
        inst, ph = self.inst[sym], self.phase[sym]
        if ph == "closed":
            return reject("market_closed")
        if ph == "halted":
            return reject("halted")
        if qty <= 0 or qty % inst["lot"] != 0 or qty > inst["max_qty"]:
            return reject("bad_qty")
        has_price = kind in ("limit", "stop_limit")
        has_stop = kind in ("stop", "stop_limit")
        if has_price and (c["price"] <= 0 or c["price"] % inst["tick"] != 0):
            return reject("bad_price")
        if has_stop and (c["stop_price"] <= 0 or c["stop_price"] % inst["tick"] != 0):
            return reject("bad_price")
        if kind == "market" and tif not in ("IOC", "FOK"):
            return reject("bad_tif")
        if has_stop and tif in ("IOC", "FOK"):
            return reject("bad_tif")
        plain_resting_limit = kind == "limit" and tif in ("GTC", "DAY")
        if post and not plain_resting_limit:
            return reject("bad_flags")
        if peak is not None and (not plain_resting_limit or peak <= 0 or peak > qty or peak % inst["lot"] != 0):
            return reject("bad_flags")
        if ph == "call" and (kind == "market" or tif in ("IOC", "FOK") or post):
            return reject("call_phase")
        if has_price and not self.band_ok(sym, c["price"]):
            return reject("price_band")
        if tif in ("GTC", "DAY") and self.n_open(c["owner"]) >= self.limits(c["owner"])["max_open_orders"]:
            return reject("order_limit")
        if self.breaches(c["owner"], sym, side, qty):
            return reject("position_limit")
        if has_stop and self.last[sym] is not None and self.triggers(side, c["stop_price"], self.last[sym]):
            return reject("stop_would_trigger")
        if post and ph == "continuous" and self.crosses_best(sym, side, c["price"]):
            return reject("would_cross")

        self.used.add(c["id"])
        self.n_accepted += 1
        o = {"id": c["id"], "owner": c["owner"], "sym": sym, "side": side, "kind": kind, "qty": qty,
             "price": c["price"] if has_price else None, "stop": c["stop_price"] if has_stop else None,
             "tif": tif, "post": post, "peak": peak, "stp": c.get("stp") or "CR",
             "acc": self.n_accepted, "stamp": 0, "shown": 0, "parked": False}
        self.emit(type="accepted", id=o["id"])
        if has_stop:
            o["parked"] = True
            self.open.append(o)
        elif ph == "call":
            self.join_book(o)
        else:
            self.execute(o, as_market=(kind == "market"))

    # ------------------------------------------------------------------ section 8
    def execute(self, o, as_market):
        cap = None
        if as_market:
            band = self.inst[o["sym"]]["band"]
            cap = self.ref(o["sym"]) + band if o["side"] == "buy" else self.ref(o["sym"]) - band
        if o["tif"] == "FOK":
            sim = copy.deepcopy(self)
            probe = dict(o)
            sim.loop(probe, as_market, cap)
            if o["qty"] - probe["qty"] < o["qty"]:
                self.emit(type="canceled", id=o["id"], reason="fok", remaining=o["qty"])
                return
        why = self.loop(o, as_market, cap)
        if o["qty"] == 0:
            return
        if why == "stp":
            return                                          # already canceled in the loop
        if as_market:
            self.emit(type="canceled", id=o["id"], reason="band" if why == "band" else "ioc", remaining=o["qty"])
        elif o["tif"] in ("IOC", "FOK"):
            self.emit(type="canceled", id=o["id"], reason="ioc", remaining=o["qty"])
        else:
            self.join_book(o)

    def loop(self, o, as_market, cap):
        buy = o["side"] == "buy"
        while o["qty"] > 0:
            opp = self.resting(o["sym"], "sell" if buy else "buy")
            if not opp:
                return "empty"
            top = opp[0]
            p = top["price"]
            if not as_market and (p > o["price"] if buy else p < o["price"]):
                return "limit"
            if as_market and (p > cap if buy else p < cap):
                return "band"
            if top["owner"] == o["owner"]:
                if o["stp"] in ("CR", "CB"):
                    self.open.remove(top)
                    self.emit(type="canceled", id=top["id"], reason="stp", remaining=top["qty"])
                if o["stp"] in ("CI", "CB"):
                    self.emit(type="canceled", id=o["id"], reason="stp", remaining=o["qty"])
                    return "stp"
                continue
            q = min(o["qty"], top["shown"])
            o["qty"] -= q
            top["qty"] -= q
            top["shown"] -= q
            if top["qty"] == 0:
                self.open.remove(top)
            elif top["shown"] == 0:
                top["shown"] = min(top["peak"], top["qty"])
                self.stamp += 1
                top["stamp"] = self.stamp
            self.continuous_trade(o["sym"], p, q, top, o)
        return "done"

    def tier(self, volume):
        pick = None
        for t in self.cfg["fees"]["tiers"]:
            if t["from"] <= volume:
                pick = t
        return pick

    @staticmethod
    def fee(notional, bps):
        raw = notional * abs(bps)
        cents, rest = divmod(raw, 10000)
        if rest * 2 >= 10000:
            cents += 1
        return cents if bps >= 0 else -cents

    def settle(self, owner, sym, side, price, q, fee):
        a = self.acct(owner)
        if side == "buy":
            a["pos"][sym] += q
            a["cash"] -= price * q
        else:
            a["pos"][sym] -= q
            a["cash"] += price * q
        a["cash"] -= fee
        a["fees"] += fee
        a["volume"] += price * q

    def note_trade(self, sym, price, q):
        self.last[sym] = price
        d = self.day[sym]
        if d["trades"] == 0:
            d["open"] = d["high"] = d["low"] = price
        d["high"] = max(d["high"], price)
        d["low"] = min(d["low"], price)
        d["volume"] += q
        d["trades"] += 1
        d["notional"] += price * q

    def evaluate_stops(self, sym, price):
        hit = [o for o in self.open if o["parked"] and o["sym"] == sym and self.triggers(o["side"], o["stop"], price)]
        hit.sort(key=lambda o: o["acc"])
        for o in hit:
            self.open.remove(o)
            self.queue.append(o)

    def continuous_trade(self, sym, price, q, maker, taker):
        notional = price * q
        mfee = self.fee(notional, self.tier(self.acct(maker["owner"])["volume"])["maker_bps"])
        tfee = self.fee(notional, self.tier(self.acct(taker["owner"])["volume"])["taker_bps"])
        self.settle(maker["owner"], sym, maker["side"], price, q, mfee)
        self.settle(taker["owner"], sym, taker["side"], price, q, tfee)
        self.note_trade(sym, price, q)
        self.emit(type="trade", symbol=sym, price=price, qty=q, maker=maker["id"], taker=taker["id"],
                  maker_fee=mfee, taker_fee=tfee)
        self.evaluate_stops(sym, price)

    # ------------------------------------------------------------------ cancels (section 12)
    def find(self, oid):
        for o in self.open:
            if o["id"] == oid:
                return o
        return None

    def do_cancel(self, c):
        o = self.find(c["id"])
        if o is None:
            return self.emit(type="rejected", id=c["id"], reason="unknown_order")
        self.open.remove(o)
        self.emit(type="canceled", id=o["id"], reason="user", remaining=o["qty"])

    def do_mass_cancel(self, c):
        sym = c.get("symbol")
        if sym is not None and sym not in self.inst:
            return self.emit(type="rejected", id=None, reason="unknown_symbol")
        mine = [o for o in self.open if o["owner"] == c["owner"] and (sym is None or o["sym"] == sym)]
        for o in sorted(mine, key=lambda o: o["acc"]):
            self.open.remove(o)
            self.emit(type="canceled", id=o["id"], reason="mass", remaining=o["qty"])

    # ------------------------------------------------------------------ amend (section 13)
    def do_amend(self, c):
        def reject(reason):
            self.emit(type="rejected", id=c["id"], reason=reason)

        o = self.find(c["id"])
        if o is None:
            return reject("unknown_order")
        if o["parked"]:
            return reject("not_amendable")
        sym = o["sym"]
        inst, ph = self.inst[sym], self.phase[sym]
        if ph == "closed":
            return reject("market_closed")
        if ph == "halted":
            return reject("halted")
        qty = o["qty"] if c.get("qty") is None else c["qty"]
        price = o["price"] if c.get("price") is None else c["price"]
        if qty <= 0 or qty % inst["lot"] != 0 or qty > inst["max_qty"]:
            return reject("bad_qty")
        if price <= 0 or price % inst["tick"] != 0:
            return reject("bad_price")
        if price != o["price"] and not self.band_ok(sym, price):
            return reject("price_band")
        if qty > o["qty"] and self.breaches(o["owner"], sym, o["side"], qty - o["qty"]):
            return reject("position_limit")
        keeps = price == o["price"] and qty <= o["qty"]
        if o["post"] and ph == "continuous" and not keeps and self.crosses_best(sym, o["side"], price):
            return reject("would_cross")
        if keeps:
            cut = o["qty"] - qty
            hidden = o["qty"] - o["shown"]
            from_shown = max(0, cut - hidden)
            o["qty"] = qty
            o["shown"] -= from_shown
            return self.emit(type="amended", id=o["id"], qty=qty, price=price, priority="kept")
        self.open.remove(o)
        o["qty"], o["price"] = qty, price
        self.emit(type="amended", id=o["id"], qty=qty, price=price, priority="lost")
        if ph == "continuous":
            self.execute(o, as_market=False)
        else:
            self.join_book(o)

    # ------------------------------------------------------------------ phases, auction
    def do_phase(self, c):
        sym, to = c["symbol"], c["to"]
        if sym not in self.inst:
            return self.emit(type="rejected", id=None, reason="unknown_symbol")
        cur = self.phase[sym]
        ok = {"closed": ["call"], "call": ["continuous", "closed"],
              "continuous": ["call", "halted", "closed"], "halted": ["call", "closed"]}
        if to not in ok[cur]:
            return self.emit(type="rejected", id=None, reason="bad_transition")
        price = None
        if cur == "call":
            price = self.uncross(sym)
        if to == "closed":
            dying = [o for o in self.open if o["sym"] == sym and o["tif"] == "DAY"]
            for o in sorted(dying, key=lambda o: o["acc"]):
                self.open.remove(o)
                self.emit(type="canceled", id=o["id"], reason="expired", remaining=o["qty"])
        if cur == "closed":
            self.day[sym] = self._new_day()
        self.phase[sym] = to
        self.emit(type="phase", symbol=sym, phase=to)
        if price is not None and to == "continuous":
            self.evaluate_stops(sym, price)

    def indicative(self, sym):
        bids, asks = self.resting(sym, "buy"), self.resting(sym, "sell")
        ref = self.ref(sym)
        found = None
        for p in sorted({o["price"] for o in bids + asks}):
            b = sum(o["qty"] for o in bids if o["price"] >= p)
            s = sum(o["qty"] for o in asks if o["price"] <= p)
            m = min(b, s)
            if m <= 0:
                continue
            rank = (m, -abs(b - s), -abs(p - ref), p)       # bigger is better at every position
            if found is None or rank > found[0]:
                found = (rank, p, m)
        return (None, 0) if found is None else (found[1], found[2])

    def uncross(self, sym):
        price, total = self.indicative(sym)
        if price is not None:
            bids = [o for o in self.resting(sym, "buy") if o["price"] >= price]
            asks = [o for o in self.resting(sym, "sell") if o["price"] <= price]
            touched = []
            while bids and asks:
                b, s = bids[0], asks[0]
                q = min(b["qty"], s["qty"])
                fee = self.fee(price * q, self.cfg["fees"]["auction_bps"])
                self.settle(b["owner"], sym, "buy", price, q, fee)
                self.settle(s["owner"], sym, "sell", price, q, fee)
                self.note_trade(sym, price, q)
                self.emit(type="auction_trade", symbol=sym, price=price, qty=q, buy=b["id"], sell=s["id"],
                          buy_fee=fee, sell_fee=fee)
                for o, row in ((b, bids), (s, asks)):
                    o["qty"] -= q
                    if o not in touched:
                        touched.append(o)
                    if o["qty"] == 0:
                        row.pop(0)
                        self.open.remove(o)
            for o in touched:
                if o["qty"] > 0:
                    o["shown"] = o["qty"] if o["peak"] is None else min(o["peak"], o["qty"])
        self.emit(type="uncross", symbol=sym, price=price, qty=total)
        return price

    # ------------------------------------------------------------------ market data, queries
    def publish(self):
        for sym in self.syms:
            if self.phase[sym] == "continuous":
                q = []
                for side in ("buy", "sell"):
                    rows = self.resting(sym, side)
                    if rows:
                        best = rows[0]["price"]
                        q += [best, sum(o["shown"] for o in rows if o["price"] == best)]
                    else:
                        q += [None, 0]
                if self.qmem[sym] != q:
                    self.qmem[sym] = q
                    self.emit(type="quote", symbol=sym, bid=q[0], bid_qty=q[1], ask=q[2], ask_qty=q[3])
            else:
                self.qmem[sym] = None
            if self.phase[sym] == "call":
                ind = self.indicative(sym)
                if self.imem[sym] != ind:
                    self.imem[sym] = ind
                    self.emit(type="indicative", symbol=sym, price=ind[0], qty=ind[1])
            else:
                self.imem[sym] = None

    def query(self, c):
        if c["what"] == "account":
            a = self.acct(c["owner"])
            return {"type": "account", "owner": c["owner"], "positions": dict(a["pos"]), "cash": a["cash"],
                    "fees": a["fees"], "volume": a["volume"], "open_orders": self.n_open(c["owner"]),
                    "open_buy": {s: self.open_qty(c["owner"], s, "buy") for s in self.syms},
                    "open_sell": {s: self.open_qty(c["owner"], s, "sell") for s in self.syms}}
        sym = c["symbol"]
        if sym not in self.inst:
            return {"type": "rejected", "id": None, "reason": "unknown_symbol"}
        if c["what"] == "stats":
            d = self.day[sym]
            return {"type": "stats", "symbol": sym, "last": self.last[sym], "open": d["open"], "high": d["high"],
                    "low": d["low"], "volume": d["volume"], "trades": d["trades"],
                    "vwap": d["notional"] // d["volume"] if d["volume"] else None}
        depth = {}
        for side in ("buy", "sell"):
            levels = []
            for o in self.resting(sym, side):
                if levels and levels[-1][0] == o["price"]:
                    levels[-1][1] += o["shown"]
                    levels[-1][2] += 1
                else:
                    levels.append([o["price"], o["shown"], 1])
            depth[side] = levels
        stops = [o["id"] for o in sorted((o for o in self.open if o["parked"] and o["sym"] == sym),
                                         key=lambda o: o["acc"])]
        return {"type": "book", "symbol": sym, "phase": self.phase[sym], "bids": depth["buy"],
                "asks": depth["sell"], "stops": stops, "last": self.last[sym]}


# --------------------------------------------------------------------------- configuration loading
import json as _json
import os as _os

_DEFAULT = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "config", "venue.json")
_Core = Exchange


def _load(config):
    if config is None:
        config = _DEFAULT
    if isinstance(config, (str, _os.PathLike)):
        with open(config, encoding="utf-8") as handle:
            config = _json.load(handle)
    return copy.deepcopy(config)


class Exchange(_Core):
    def __init__(self, config=None):
        super().__init__(_load(config))

    @classmethod
    def restore(cls, config, state):
        return super().restore.__func__(cls, _load(config), state)


__all__ = ["Exchange"]
