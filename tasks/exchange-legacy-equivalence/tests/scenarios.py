"""Hand-derived rule scenarios for the Harbor Exchange conformance suite.

Every expected event list below was derived by hand from docs/RULEBOOK.md (the rule is
named in each scenario), not copied from an implementation. A step is either
`(command, expected_events)` or a bare command whose output is not checked (set-up).
"""

# --------------------------------------------------------------------------- configurations
ALFA = {"symbol": "ALFA", "tick": 5, "lot": 10, "max_qty": 1000, "band": 100, "ref_price": 1000}
BRVO = {"symbol": "BRVO", "tick": 1, "lot": 1, "max_qty": 500, "band": 20, "ref_price": 250}
XMPL = {"symbol": "XMPL", "tick": 5, "lot": 10, "max_qty": 1000, "band": 100, "ref_price": 1000}
NO_FEES = [{"from": 0, "maker_bps": 0, "taker_bps": 0}]


def cfg(instruments, tiers=None, auction_bps=0, default=(20, 5000), owners=None):
    return {
        "instruments": instruments,
        "fees": {"tiers": tiers or NO_FEES, "auction_bps": auction_bps},
        "limits": {
            "default": {"max_open_orders": default[0], "max_position": default[1]},
            "owners": {k: {"max_open_orders": v[0], "max_position": v[1]} for k, v in (owners or {}).items()},
        },
    }


ZERO = cfg([ALFA, BRVO])
APPX = cfg([XMPL])


# --------------------------------------------------------------------------- commands
def N(oid, owner, side, qty, price=None, sym="ALFA", kind="limit", **extra):
    cmd = {"type": "new", "id": oid, "owner": owner, "symbol": sym, "side": side, "kind": kind, "qty": qty}
    if price is not None:
        cmd["price"] = price
    cmd.update(extra)
    return cmd


def C(oid):
    return {"type": "cancel", "id": oid}


def A(oid, qty=None, price=None):
    return {"type": "amend", "id": oid, "qty": qty, "price": price}


def MC(owner, sym=None):
    return {"type": "mass_cancel", "owner": owner, "symbol": sym}


def PH(sym, to):
    return {"type": "phase", "symbol": sym, "to": to}


def QB(sym):
    return {"type": "query", "what": "book", "symbol": sym}


def QS(sym):
    return {"type": "query", "what": "stats", "symbol": sym}


def QA(owner):
    return {"type": "query", "what": "account", "owner": owner}


def OPEN(sym="ALFA"):
    return [PH(sym, "call"), PH(sym, "continuous")]


# --------------------------------------------------------------------------- events
def acc(oid):
    return {"type": "accepted", "id": oid}


def rej(oid, reason):
    return {"type": "rejected", "id": oid, "reason": reason}


def tr(price, qty, maker, taker, mf=0, tf=0, sym="ALFA"):
    return {"type": "trade", "symbol": sym, "price": price, "qty": qty, "maker": maker, "taker": taker,
            "maker_fee": mf, "taker_fee": tf}


def atr(price, qty, buy, sell, fee=0, sym="ALFA"):
    return {"type": "auction_trade", "symbol": sym, "price": price, "qty": qty, "buy": buy, "sell": sell,
            "buy_fee": fee, "sell_fee": fee}


def can(oid, reason, remaining):
    return {"type": "canceled", "id": oid, "reason": reason, "remaining": remaining}


def trig(oid):
    return {"type": "triggered", "id": oid}


def am(oid, qty, price, priority):
    return {"type": "amended", "id": oid, "qty": qty, "price": price, "priority": priority}


def ph(sym, phase):
    return {"type": "phase", "symbol": sym, "phase": phase}


def unc(price, qty, sym="ALFA"):
    return {"type": "uncross", "symbol": sym, "price": price, "qty": qty}


def quo(bid, bid_qty, ask, ask_qty, sym="ALFA"):
    return {"type": "quote", "symbol": sym, "bid": bid, "bid_qty": bid_qty, "ask": ask, "ask_qty": ask_qty}


def ind(price, qty, sym="ALFA"):
    return {"type": "indicative", "symbol": sym, "price": price, "qty": qty}


def book(sym, phase, bids, asks, stops, last):
    return {"type": "book", "symbol": sym, "phase": phase, "bids": bids, "asks": asks, "stops": stops, "last": last}


def stats(sym, last, open_, high, low, volume, trades, vwap):
    return {"type": "stats", "symbol": sym, "last": last, "open": open_, "high": high, "low": low,
            "volume": volume, "trades": trades, "vwap": vwap}


def acct(owner, positions=None, cash=0, fees=0, volume=0, open_orders=0, open_buy=None, open_sell=None,
         syms=("ALFA", "BRVO")):
    def full(values):
        return {s: (values or {}).get(s, 0) for s in syms}
    return {"type": "account", "owner": owner, "positions": full(positions), "cash": cash, "fees": fees,
            "volume": volume, "open_orders": open_orders, "open_buy": full(open_buy), "open_sell": full(open_sell)}


# --------------------------------------------------------------------------- scenario list
SCENARIOS = []


def S(name, rule, config, *steps):
    flat = []
    for step in steps:
        if isinstance(step, list):                       # OPEN() expands to several unchecked commands
            flat.extend((cmd, None) for cmd in step)
        elif isinstance(step, dict):
            flat.append((step, None))
        else:
            flat.append((step[0], step[1]))
    SCENARIOS.append({"name": name, "rule": rule, "config": config, "steps": flat})


# ---- Appendix A ------------------------------------------------------------------------
S("worked example A.1: opening the market", "A.1", APPX,
  (PH("XMPL", "call"), [ph("XMPL", "call"), ind(None, 0, "XMPL")]),
  (PH("XMPL", "continuous"), [unc(None, 0, "XMPL"), ph("XMPL", "continuous"), quo(None, 0, None, 0, "XMPL")]))

S("worked example A.2: an iceberg is replenished behind the queue", "A.2/10.3", APPX,
  OPEN("XMPL"),
  (N("i1", "ann", "sell", 60, 1000, "XMPL", display=20), [acc("i1"), quo(None, 0, 1000, 20, "XMPL")]),
  (N("p1", "bob", "sell", 30, 1000, "XMPL"), [acc("p1"), quo(None, 0, 1000, 50, "XMPL")]),
  (N("t1", "cyd", "buy", 70, 1000, "XMPL", tif="IOC"),
   [acc("t1"), tr(1000, 20, "i1", "t1", sym="XMPL"), tr(1000, 30, "p1", "t1", sym="XMPL"),
    tr(1000, 20, "i1", "t1", sym="XMPL"), quo(None, 0, 1000, 20, "XMPL")]))

S("worked example A.3: stops activate after the triggering order, first triggered first", "A.3/11.4", APPX,
  OPEN("XMPL"),
  (N("a1", "ann", "sell", 10, 1010, "XMPL"), [acc("a1"), quo(None, 0, 1010, 10, "XMPL")]),
  (N("a2", "ann", "sell", 10, 1020, "XMPL"), [acc("a2")]),
  (N("a3", "ann", "sell", 20, 1030, "XMPL"), [acc("a3")]),
  (N("s1", "bob", "buy", 10, None, "XMPL", kind="stop", stop_price=1010), [acc("s1")]),
  (N("s2", "cyd", "buy", 10, None, "XMPL", kind="stop", stop_price=1020), [acc("s2")]),
  (N("s3", "dee", "buy", 10, 1030, "XMPL", kind="stop_limit", stop_price=1010), [acc("s3")]),
  (N("m1", "eve", "buy", 20, 1020, "XMPL", tif="IOC"),
   [acc("m1"), tr(1010, 10, "a1", "m1", sym="XMPL"), tr(1020, 10, "a2", "m1", sym="XMPL"),
    trig("s1"), tr(1030, 10, "a3", "s1", sym="XMPL"),
    trig("s3"), tr(1030, 10, "a3", "s3", sym="XMPL"),
    trig("s2"), can("s2", "ioc", 10), quo(None, 0, None, 0, "XMPL")]))

S("worked example A.4: a call auction", "A.4/14", APPX,
  (PH("XMPL", "call"), [ph("XMPL", "call"), ind(None, 0, "XMPL")]),
  (N("b1", "ann", "buy", 50, 1010, "XMPL"), [acc("b1")]),
  (N("b2", "bob", "buy", 30, 1000, "XMPL"), [acc("b2")]),
  (N("s1", "cyd", "sell", 40, 990, "XMPL"), [acc("s1"), ind(1010, 40, "XMPL")]),
  (N("s2", "dee", "sell", 60, 1010, "XMPL"), [acc("s2"), ind(1010, 50, "XMPL")]),
  (PH("XMPL", "continuous"),
   [atr(1010, 40, "b1", "s1", sym="XMPL"), atr(1010, 10, "b1", "s2", sym="XMPL"), unc(1010, 50, "XMPL"),
    ph("XMPL", "continuous"), quo(1000, 30, 1010, 50, "XMPL")]),
  (QS("XMPL"), [stats("XMPL", 1010, 1010, 1010, 1010, 50, 2, 1010)]))

FEES_A5 = cfg([XMPL], tiers=[{"from": 0, "maker_bps": 10, "taker_bps": 30},
                             {"from": 20000, "maker_bps": -5, "taker_bps": 20}])
S("worked example A.5: fee tiers, rounding and a rebate", "A.5/16", FEES_A5,
  OPEN("XMPL"),
  (N("a1", "ann", "sell", 10, 1050, "XMPL"), [acc("a1"), quo(None, 0, 1050, 10, "XMPL")]),
  (N("b1", "bob", "buy", 10, 1050, "XMPL"),
   [acc("b1"), tr(1050, 10, "a1", "b1", 11, 32, "XMPL"), quo(None, 0, None, 0, "XMPL")]),
  (N("a2", "ann", "sell", 10, 1000, "XMPL"), [acc("a2"), quo(None, 0, 1000, 10, "XMPL")]),
  (N("b2", "bob", "buy", 10, 1000, "XMPL"),
   [acc("b2"), tr(1000, 10, "a2", "b2", 10, 30, "XMPL"), quo(None, 0, None, 0, "XMPL")]),
  (N("a3", "ann", "sell", 10, 1050, "XMPL"), [acc("a3"), quo(None, 0, 1050, 10, "XMPL")]),
  (N("b3", "bob", "buy", 10, 1050, "XMPL"),
   [acc("b3"), tr(1050, 10, "a3", "b3", -5, 21, "XMPL"), quo(None, 0, None, 0, "XMPL")]),
  (QA("ann"), [acct("ann", {"XMPL": -30}, 30984, 16, 31000, syms=("XMPL",))]),
  (QA("bob"), [acct("bob", {"XMPL": 30}, -31083, 83, 31000, syms=("XMPL",))]))

# ---- section 6: order entry ---------------------------------------------------------------
S("the id of an accepted stop is used up; a rejected id is not", "6.1(2)/6.2", ZERO,
  OPEN(),
  (N("st1", "ann", "buy", 10, None, kind="stop", stop_price=1010), [acc("st1")]),
  (C("st1"), [can("st1", "user", 10)]),
  (N("st1", "bob", "sell", 10, 1000), [rej("st1", "duplicate_id")]),
  (N("x1", "ann", "buy", 0, 1000), [rej("x1", "bad_qty")]),
  (N("x1", "ann", "buy", 10, 1000), [acc("x1"), quo(1000, 10, None, 0)]))

S("entry checks: quantity, price, tif and flags, in rulebook order", "6.1(4-9)", ZERO,
  OPEN(),
  (N("v1", "ann", "buy", -10, 1000), [rej("v1", "bad_qty")]),
  (N("v2", "ann", "buy", 15, 1000), [rej("v2", "bad_qty")]),
  (N("v3", "ann", "buy", 1010, 1000), [rej("v3", "bad_qty")]),
  (N("v4", "ann", "buy", 10, 1003), [rej("v4", "bad_price")]),
  (N("v5", "ann", "buy", 10, 1003, kind="market"), [rej("v5", "bad_tif")]),
  (N("v6", "ann", "buy", 10, None, kind="stop", stop_price=1010, tif="IOC"), [rej("v6", "bad_tif")]),
  (N("v7", "ann", "buy", 10, 1000, tif="IOC", post_only=True), [rej("v7", "bad_flags")]),
  (N("v8", "ann", "buy", 10, 1000, display=20), [rej("v8", "bad_flags")]),
  (N("v9", "ann", "buy", 20, 1000, display=15), [rej("v9", "bad_flags")]),
  (N("v10", "ann", "buy", 10, None, kind="market", tif="IOC", display=10), [rej("v10", "bad_flags")]),
  (N("v11", "ann", "buy", 10, 2000, display=20), [rej("v11", "bad_flags")]),
  (N("v12", "ann", "buy", 10, 1200), [rej("v12", "price_band")]),
  (N("v13", "ann", "buy", 20, 1000, display=20), [acc("v13"), quo(1000, 20, None, 0)]),
  (N("v13", "ann", "buy", 0, 1000), [rej("v13", "duplicate_id")]))

S("a stop price must be on the tick grid", "6.1(5)", ZERO,
  OPEN(),
  (N("s1", "ann", "buy", 10, None, kind="stop", stop_price=1012), [rej("s1", "bad_price")]),
  (N("s2", "ann", "sell", 10, 990, kind="stop_limit", stop_price=993), [rej("s2", "bad_price")]),
  (N("s3", "ann", "buy", 10, None, kind="stop", stop_price=0), [rej("s3", "bad_price")]),
  (N("s4", "ann", "sell", 10, 993, kind="stop_limit", stop_price=990), [rej("s4", "bad_price")]))

S("a price exactly on the band edge is acceptable, for orders and amendments", "6.1(9)/13.1(6)", ZERO,
  OPEN(),
  (N("b1", "ann", "buy", 10, 900), [acc("b1"), quo(900, 10, None, 0)]),
  (N("b2", "ann", "buy", 10, 895), [rej("b2", "price_band")]),
  (N("s1", "bob", "sell", 10, 1100), [acc("s1"), quo(900, 10, 1100, 10)]),
  (N("s2", "bob", "sell", 10, 1105), [rej("s2", "price_band")]),
  (A("b1", price=895), [rej("b1", "price_band")]),
  (A("s1", price=1095), [am("s1", 10, 1095, "lost"), quo(900, 10, 1095, 10)]),
  (A("s1", price=1100), [am("s1", 10, 1100, "lost"), quo(900, 10, 1100, 10)]))

S("post-only: an order priced at the opposite best would cross", "6.1(13)/13.1(8)", ZERO,
  OPEN(),
  (N("s1", "ann", "sell", 10, 1000), [acc("s1"), quo(None, 0, 1000, 10)]),
  (N("p1", "bob", "buy", 10, 1000, post_only=True), [rej("p1", "would_cross")]),
  (N("p2", "bob", "buy", 10, 995, post_only=True), [acc("p2"), quo(995, 10, 1000, 10)]),
  (A("p2", price=1000), [rej("p2", "would_cross")]),
  (A("p2", qty=20), [am("p2", 20, 995, "lost"), quo(995, 20, 1000, 10)]),
  (N("p3", "ann", "sell", 10, 995, post_only=True), [rej("p3", "would_cross")]))

S("what a call does not accept", "6.1(6,8)", ZERO,
  PH("ALFA", "call"),
  (N("p1", "ann", "buy", 10, 1000, post_only=True), [rej("p1", "call_phase")]),
  (N("m1", "ann", "buy", 10, None, kind="market", tif="IOC"), [rej("m1", "call_phase")]),
  (N("i1", "ann", "buy", 10, 1000, tif="FOK"), [rej("i1", "call_phase")]),
  (N("m2", "ann", "buy", 10, None, kind="market"), [rej("m2", "bad_tif")]),
  (N("l1", "ann", "buy", 10, 1000, tif="DAY"), [acc("l1")]),
  (N("st", "ann", "buy", 10, None, kind="stop", stop_price=1010), [acc("st")]),
  (QB("ALFA"), [book("ALFA", "call", [[1000, 10, 1]], [], ["st"], None)]))

S("a stop that would trigger at the last price is rejected, buy and sell alike", "6.1(12)/11.2", ZERO,
  OPEN(),
  N("a1", "ann", "sell", 10, 1000),
  N("b1", "bob", "buy", 10, 1000),
  (N("s1", "cyd", "sell", 10, None, kind="stop", stop_price=1000), [rej("s1", "stop_would_trigger")]),
  (N("s2", "cyd", "buy", 10, None, kind="stop", stop_price=1000), [rej("s2", "stop_would_trigger")]),
  (N("s3", "cyd", "sell", 10, None, kind="stop", stop_price=995), [acc("s3")]),
  (N("s4", "cyd", "buy", 10, None, kind="stop", stop_price=1005), [acc("s4")]),
  (QB("ALFA"), [book("ALFA", "continuous", [], [], ["s3", "s4"], 1000)]))

TINY_1_30 = cfg([ALFA, BRVO], owners={"tiny": (1, 30)})
S("order_limit is checked before position_limit and only for GTC/DAY orders", "6.1(10,11)", TINY_1_30,
  OPEN(),
  (N("t1", "tiny", "buy", 10, 990), [acc("t1"), quo(990, 10, None, 0)]),
  (N("t2", "tiny", "buy", 40, 990), [rej("t2", "order_limit")]),
  (N("t3", "tiny", "buy", 40, 990, tif="IOC"), [rej("t3", "position_limit")]),
  (N("t4", "tiny", "buy", 20, 990, tif="IOC"), [acc("t4"), can("t4", "ioc", 20)]))

# ---- sections 8-10: matching ---------------------------------------------------------------
S("IOC, FOK and market orders", "8.2-8.4", ZERO,
  OPEN(),
  N("s1", "ann", "sell", 20, 1000),
  N("s2", "ann", "sell", 20, 1010),
  (N("i1", "bob", "buy", 30, 1000, tif="IOC"),
   [acc("i1"), tr(1000, 20, "s1", "i1"), can("i1", "ioc", 10), quo(None, 0, 1010, 20)]),
  (N("f1", "bob", "buy", 30, 1010, tif="FOK"), [acc("f1"), can("f1", "fok", 30)]),
  (N("f2", "bob", "buy", 20, 1010, tif="FOK"), [acc("f2"), tr(1010, 20, "s2", "f2"), quo(None, 0, None, 0)]),
  (N("m1", "bob", "buy", 10, None, kind="market", tif="IOC"), [acc("m1"), can("m1", "ioc", 10)]),
  (N("m2", "bob", "sell", 10, None, kind="market", tif="FOK"), [acc("m2"), can("m2", "fok", 10)]))

S("self-trade prevention follows the mode of the incoming order", "9.1", ZERO,
  OPEN(),
  (N("r1", "ann", "sell", 10, 1000, stp="CI"), [acc("r1"), quo(None, 0, 1000, 10)]),
  (N("r2", "bob", "sell", 10, 1000), [acc("r2"), quo(None, 0, 1000, 20)]),
  (N("t1", "ann", "buy", 10, 1000, stp="CR"),
   [acc("t1"), can("r1", "stp", 10), tr(1000, 10, "r2", "t1"), quo(None, 0, None, 0)]),
  (N("r3", "ann", "sell", 10, 1000, stp="CR"), [acc("r3"), quo(None, 0, 1000, 10)]),
  (N("t2", "ann", "buy", 20, 1000, stp="CI"), [acc("t2"), can("t2", "stp", 20)]),
  (N("t3", "ann", "buy", 20, 1000, stp="CB"),
   [acc("t3"), can("r3", "stp", 10), can("t3", "stp", 20), quo(None, 0, None, 0)]))

S("fill-or-kill tests exactly what the loop would execute (STP and icebergs)", "8.2/9/10", ZERO,
  OPEN(),
  (N("i1", "bob", "sell", 40, 1000, display=10), [acc("i1"), quo(None, 0, 1000, 10)]),
  (N("o1", "ann", "sell", 10, 1000), [acc("o1"), quo(None, 0, 1000, 20)]),
  (N("f1", "ann", "buy", 20, 1000, tif="FOK", stp="CI"), [acc("f1"), can("f1", "fok", 20)]),
  (N("f0", "ann", "buy", 20, 1000, tif="FOK", stp="CB"), [acc("f0"), can("f0", "fok", 20)]),
  (QB("ALFA"), [book("ALFA", "continuous", [], [[1000, 20, 2]], [], None)]),
  (N("f2", "ann", "buy", 10, 1000, tif="FOK", stp="CI"), [acc("f2"), tr(1000, 10, "i1", "f2")]),
  (N("f3", "ann", "buy", 40, 1000, tif="FOK", stp="CR"), [acc("f3"), can("f3", "fok", 40)]),
  (N("f4", "ann", "buy", 20, 1000, tif="FOK", stp="CR"),
   [acc("f4"), can("o1", "stp", 10), tr(1000, 10, "i1", "f4"), tr(1000, 10, "i1", "f4"),
    quo(None, 0, 1000, 10)]))

S("the band cap of a market order is fixed when it starts; FOK respects it", "8.1/8.2", ZERO,
  OPEN(),
  N("a1", "ann", "sell", 10, 1100),
  N("b1", "bob", "buy", 10, 1100),
  (N("a2", "ann", "sell", 10, 1200), [acc("a2"), quo(None, 0, 1200, 10)]),
  (N("a3", "ann", "sell", 10, 1050), [acc("a3"), quo(None, 0, 1050, 10)]),
  (N("b2", "bob", "buy", 10, 1050), [acc("b2"), tr(1050, 10, "a3", "b2"), quo(None, 0, 1200, 10)]),
  (N("a4", "ann", "sell", 10, 1100), [acc("a4"), quo(None, 0, 1100, 10)]),
  (N("x1", "ann", "sell", 10, 1155), [rej("x1", "price_band")]),
  (N("f1", "cyd", "buy", 20, None, kind="market", tif="FOK"), [acc("f1"), can("f1", "fok", 20)]),
  (N("m1", "cyd", "buy", 20, None, kind="market", tif="IOC"),
   [acc("m1"), tr(1100, 10, "a4", "m1"), can("m1", "band", 10), quo(None, 0, 1200, 10)]),
  (N("m2", "cyd", "buy", 10, None, kind="market", tif="IOC"),
   [acc("m2"), tr(1200, 10, "a2", "m2"), quo(None, 0, None, 0)]))

S("band cap on the sell side", "8.1", ZERO,
  OPEN(),
  N("b1", "ann", "buy", 10, 900),
  N("s0", "bob", "sell", 10, 900),
  N("b2", "ann", "buy", 10, 800),
  N("b3", "ann", "buy", 10, 950),
  (N("s1", "bob", "sell", 10, 950), [acc("s1"), tr(950, 10, "b3", "s1"), quo(800, 10, None, 0)]),
  (N("m1", "cyd", "sell", 10, None, kind="market", tif="IOC"), [acc("m1"), can("m1", "band", 10)]),
  (N("m2", "cyd", "sell", 10, None, kind="market", tif="FOK"), [acc("m2"), can("m2", "fok", 10)]))

S("an iceberg as incoming order, as amended order and when it is the only order at its price",
  "10.1-10.4/13.4", ZERO,
  OPEN(),
  (N("s1", "ann", "sell", 30, 1000), [acc("s1"), quo(None, 0, 1000, 30)]),
  (N("i1", "bob", "buy", 100, 1000, display=20), [acc("i1"), tr(1000, 30, "s1", "i1"), quo(1000, 20, None, 0)]),
  (QB("ALFA"), [book("ALFA", "continuous", [[1000, 20, 1]], [], [], 1000)]),
  (A("i1", price=995), [am("i1", 70, 995, "lost"), quo(995, 20, None, 0)]),
  (N("t1", "cyd", "sell", 30, 995, tif="IOC"),
   [acc("t1"), tr(995, 20, "i1", "t1"), tr(995, 10, "i1", "t1"), quo(995, 10, None, 0)]),
  (QA("bob"), [acct("bob", {"ALFA": 60}, -59850, 0, 59850, 1, {"ALFA": 40})]))

# ---- section 11: stops ---------------------------------------------------------------------
S("stops triggered by an activated stop join the end of the queue", "11.3/11.4", ZERO,
  OPEN(),
  (N("a1", "ann", "sell", 10, 1010), [acc("a1"), quo(None, 0, 1010, 10)]),
  N("a2", "ann", "sell", 10, 1020),
  N("a3", "ann", "sell", 30, 1030),
  N("sx", "bob", "buy", 10, None, kind="stop", stop_price=1010),
  N("sw", "cyd", "buy", 10, 1030, kind="stop_limit", stop_price=1010),
  N("sy", "dee", "buy", 10, None, kind="stop", stop_price=1020),
  (N("m1", "eve", "buy", 10, 1010, tif="IOC"),
   [acc("m1"), tr(1010, 10, "a1", "m1"),
    trig("sx"), tr(1020, 10, "a2", "sx"),
    trig("sw"), tr(1030, 10, "a3", "sw"),
    trig("sy"), tr(1030, 10, "a3", "sy"),
    quo(None, 0, 1030, 10)]))

S("an activated stop-limit rests; an activated stop is a market order with its own band cap", "11.4/11.5", ZERO,
  OPEN(),
  (N("a1", "ann", "sell", 10, 1000), [acc("a1"), quo(None, 0, 1000, 10)]),
  (N("a2", "ann", "sell", 10, 1100), [acc("a2")]),
  (N("sl", "bob", "buy", 20, 1050, kind="stop_limit", stop_price=1000), [acc("sl")]),
  (N("sm", "cyd", "buy", 30, None, kind="stop", stop_price=1000), [acc("sm")]),
  (N("b1", "dee", "buy", 10, 1000),
   [acc("b1"), tr(1000, 10, "a1", "b1"), trig("sl"), trig("sm"), tr(1100, 10, "a2", "sm"),
    can("sm", "ioc", 20), quo(1050, 20, None, 0)]),
  (A("sl", qty=10), [am("sl", 10, 1050, "kept"), quo(1050, 10, None, 0)]),
  (N("st3", "cyd", "buy", 10, None, kind="stop", stop_price=1100), [rej("st3", "stop_would_trigger")]),
  (N("st4", "cyd", "buy", 10, None, kind="stop", stop_price=1150), [acc("st4")]),
  (A("st4", qty=20), [rej("st4", "not_amendable")]))

# ---- sections 12-13: cancels and amendments ----------------------------------------------------
S("mass cancel: stops included, acceptance order, optional instrument", "12.2", ZERO,
  OPEN("ALFA"), OPEN("BRVO"),
  N("o1", "ann", "buy", 10, 990),
  N("o2", "ann", "sell", 5, 255, "BRVO"),
  N("st1", "ann", "buy", 10, None, kind="stop", stop_price=1010),
  N("o3", "bob", "buy", 10, 995),
  N("o4", "ann", "sell", 10, 1010),
  A("o1", qty=20),
  (MC("ann", "BRVO"), [can("o2", "mass", 5), quo(None, 0, None, 0, "BRVO")]),
  (MC("ann"), [can("o1", "mass", 20), can("st1", "mass", 10), can("o4", "mass", 10), quo(995, 10, None, 0)]),
  (MC("ann"), []),
  (MC("ann", "ZZZZ"), [rej(None, "unknown_symbol")]))

S("cancels are processed in every phase; new orders and amendments are not", "12.1/5.3", ZERO,
  OPEN(),
  N("o1", "ann", "buy", 10, 990),
  N("d1", "bob", "buy", 10, 985, tif="DAY"),
  (PH("ALFA", "halted"), [ph("ALFA", "halted")]),
  (N("o2", "ann", "buy", 10, 990), [rej("o2", "halted")]),
  (A("o1", qty=20), [rej("o1", "halted")]),
  (C("o1"), [can("o1", "user", 10)]),
  (C("o1"), [rej("o1", "unknown_order")]),
  (PH("ALFA", "closed"), [can("d1", "expired", 10), ph("ALFA", "closed")]),
  (N("o1", "ann", "buy", 10, 990), [rej("o1", "duplicate_id")]),
  (N("o3", "ann", "buy", 0, 993), [rej("o3", "market_closed")]),
  (N("o3", "ann", "buy", 10, 990, "ZZZZ"), [rej("o3", "unknown_symbol")]))

S("an amended quantity must respect lot and maximum; an amended price the tick", "13.1(4,5)", ZERO,
  OPEN(),
  (N("a1", "ann", "buy", 50, 990), [acc("a1"), quo(990, 50, None, 0)]),
  (A("a1", qty=25), [rej("a1", "bad_qty")]),
  (A("a1", qty=0), [rej("a1", "bad_qty")]),
  (A("a1", qty=1010), [rej("a1", "bad_qty")]),
  (A("a1", price=993), [rej("a1", "bad_price")]),
  (A("nope", qty=10), [rej("nope", "unknown_order")]))

S("reducing an order keeps its priority, takes the reserve first and frees open quantity", "13.2/15.4", ZERO,
  OPEN(),
  (N("i1", "ann", "buy", 60, 1000, display=20), [acc("i1"), quo(1000, 20, None, 0)]),
  (N("p1", "bob", "buy", 30, 1000), [acc("p1"), quo(1000, 50, None, 0)]),
  (QB("ALFA"), [book("ALFA", "continuous", [[1000, 50, 2]], [], [], None)]),
  (A("i1", qty=50), [am("i1", 50, 1000, "kept")]),
  (A("i1", qty=30), [am("i1", 30, 1000, "kept")]),
  (QA("ann"), [acct("ann", open_orders=1, open_buy={"ALFA": 30})]),
  (A("i1", qty=10), [am("i1", 10, 1000, "kept"), quo(1000, 40, None, 0)]),
  (N("t1", "cyd", "sell", 20, 1000, tif="IOC"),
   [acc("t1"), tr(1000, 10, "i1", "t1"), tr(1000, 10, "p1", "t1"), quo(1000, 20, None, 0)]),
  (A("p1", qty=20), [am("p1", 20, 1000, "kept")]))

S("an amended order that loses priority is executed as an incoming order", "13.3", ZERO,
  OPEN(),
  (N("s1", "ann", "sell", 20, 1010), [acc("s1"), quo(None, 0, 1010, 20)]),
  (N("b1", "bob", "buy", 30, 1000), [acc("b1"), quo(1000, 30, 1010, 20)]),
  (A("b1", price=1010), [am("b1", 30, 1010, "lost"), tr(1010, 20, "s1", "b1"), quo(1010, 10, None, 0)]),
  (N("s2", "ann", "sell", 10, 1020), [acc("s2"), quo(1010, 10, 1020, 10)]),
  (A("b1", qty=30), [am("b1", 30, 1010, "lost"), quo(1010, 30, 1020, 10)]))

S("amending during a call re-queues without matching and without the post-only test", "13.3/13.1(8)", ZERO,
  OPEN(),
  (N("p1", "ann", "buy", 10, 990, post_only=True), [acc("p1"), quo(990, 10, None, 0)]),
  (N("s1", "bob", "sell", 10, 1000), [acc("s1"), quo(990, 10, 1000, 10)]),
  (PH("ALFA", "call"), [ph("ALFA", "call"), ind(None, 0)]),
  (A("p1", price=1000), [am("p1", 10, 1000, "lost"), ind(1000, 10)]),
  (PH("ALFA", "continuous"), [atr(1000, 10, "p1", "s1"), unc(1000, 10), ph("ALFA", "continuous"),
                             quo(None, 0, None, 0)]))

# ---- section 14: auctions ------------------------------------------------------------------------
S("indicative price: the smallest absolute surplus breaks a tie in volume", "14.2(2)", ZERO,
  (PH("ALFA", "call"), [ph("ALFA", "call"), ind(None, 0)]),
  (N("b1", "ann", "buy", 40, 1000), [acc("b1")]),
  (N("b2", "ann", "buy", 10, 990), [acc("b2")]),
  (N("s1", "bob", "sell", 40, 990), [acc("s1"), ind(1000, 40)]),
  (N("s2", "bob", "sell", 30, 1000), [acc("s2"), ind(990, 40)]),
  (PH("ALFA", "continuous"), [atr(990, 40, "b1", "s1"), unc(990, 40), ph("ALFA", "continuous"),
                             quo(990, 10, 1000, 30)]))

S("indicative price: nearest to the reference price, then the higher price", "14.2(3,4)", ZERO,
  PH("ALFA", "call"),
  (N("b1", "ann", "buy", 20, 1005), [acc("b1")]),
  (N("s1", "bob", "sell", 20, 995), [acc("s1"), ind(1005, 20)]),
  (A("b1", price=1010), [am("b1", 20, 1010, "lost"), ind(995, 20)]),
  (PH("ALFA", "continuous"), [atr(995, 20, "b1", "s1"), unc(995, 20), ph("ALFA", "continuous"),
                             quo(None, 0, None, 0)]))

S("an iceberg takes part in an auction with its whole remaining quantity", "14.2-14.4", ZERO,
  PH("ALFA", "call"),
  (N("i1", "ann", "sell", 60, 1000, display=20), [acc("i1")]),
  (N("b1", "bob", "buy", 50, 1000), [acc("b1"), ind(1000, 50)]),
  (PH("ALFA", "continuous"), [atr(1000, 50, "b1", "i1"), unc(1000, 50), ph("ALFA", "continuous"),
                             quo(None, 0, 1000, 10)]),
  (QB("ALFA"), [book("ALFA", "continuous", [], [[1000, 10, 1]], [], 1000)]))

S("the uncross price triggers stops when continuous trading follows", "5.4(5)/11.4", ZERO,
  PH("ALFA", "call"),
  (N("st1", "cyd", "buy", 10, None, kind="stop", stop_price=1005), [acc("st1")]),
  (N("st2", "dee", "sell", 10, 990, kind="stop_limit", stop_price=1010), [acc("st2")]),
  (N("b1", "ann", "buy", 20, 1010), [acc("b1")]),
  (N("s1", "bob", "sell", 20, 1010), [acc("s1"), ind(1010, 20)]),
  (N("s2", "bob", "sell", 10, 1020), [acc("s2")]),
  (PH("ALFA", "continuous"),
   [atr(1010, 20, "b1", "s1"), unc(1010, 20), ph("ALFA", "continuous"),
    trig("st1"), tr(1020, 10, "s2", "st1"), trig("st2"), quo(None, 0, 990, 10)]))

S("a closing call is uncrossed, then DAY orders and DAY stops expire in acceptance order", "5.4(1,2)", ZERO,
  OPEN(),
  (N("g1", "ann", "buy", 10, 990), [acc("g1"), quo(990, 10, None, 0)]),
  (N("d1", "bob", "buy", 10, 995, tif="DAY"), [acc("d1"), quo(995, 10, None, 0)]),
  (N("st1", "cyd", "sell", 10, None, kind="stop", stop_price=950, tif="DAY"), [acc("st1")]),
  (N("d2", "dee", "sell", 10, 1010, tif="DAY"), [acc("d2"), quo(995, 10, 1010, 10)]),
  (N("d3", "ann", "sell", 10, 1005, tif="DAY"), [acc("d3"), quo(995, 10, 1005, 10)]),
  (A("d1", qty=20), [am("d1", 20, 995, "lost"), quo(995, 20, 1005, 10)]),
  (PH("ALFA", "call"), [ph("ALFA", "call"), ind(None, 0)]),
  (N("c1", "eve", "buy", 10, 1005, tif="DAY"), [acc("c1"), ind(1005, 10)]),
  (PH("ALFA", "closed"),
   [atr(1005, 10, "c1", "d3"), unc(1005, 10), can("d1", "expired", 20), can("st1", "expired", 10),
    can("d2", "expired", 10), ph("ALFA", "closed")]),
  (QB("ALFA"), [book("ALFA", "closed", [[990, 10, 1]], [], [], 1005)]),
  (C("g1"), [can("g1", "user", 10)]))

AUCTION_FEES = cfg([ALFA, BRVO], tiers=[{"from": 0, "maker_bps": 10, "taker_bps": 30},
                                        {"from": 10000, "maker_bps": 0, "taker_bps": 20}], auction_bps=25)
S("auction trades pay the configured auction rate and count towards the fee tier", "16.4/16.5", AUCTION_FEES,
  PH("ALFA", "call"),
  N("b1", "ann", "buy", 10, 1000),
  (N("s1", "bob", "sell", 10, 1000), [acc("s1"), ind(1000, 10)]),
  (PH("ALFA", "continuous"), [atr(1000, 10, "b1", "s1", 25), unc(1000, 10), ph("ALFA", "continuous"),
                             quo(None, 0, None, 0)]),
  (QA("ann"), [acct("ann", {"ALFA": 10}, -10025, 25, 10000)]),
  (N("s2", "bob", "sell", 10, 1000), [acc("s2"), quo(None, 0, 1000, 10)]),
  (N("b2", "ann", "buy", 10, 1000), [acc("b2"), tr(1000, 10, "s2", "b2", 0, 20), quo(None, 0, None, 0)]))

SELF_AUCTION = cfg([ALFA, BRVO], tiers=[{"from": 0, "maker_bps": 10, "taker_bps": 30}], auction_bps=10)
S("no self-trade prevention in an auction; a self-trade counts twice in volume", "14.5/16.5", SELF_AUCTION,
  PH("ALFA", "call"),
  (N("b1", "ann", "buy", 10, 1000, stp="CI"), [acc("b1")]),
  (N("s1", "ann", "sell", 10, 1000, stp="CB"), [acc("s1"), ind(1000, 10)]),
  (PH("ALFA", "continuous"), [atr(1000, 10, "b1", "s1", 10), unc(1000, 10), ph("ALFA", "continuous"),
                             quo(None, 0, None, 0)]),
  (QA("ann"), [acct("ann", {}, -20, 20, 20000)]))

# ---- section 15: risk -------------------------------------------------------------------------------
TINY_1_5000 = cfg([ALFA, BRVO], owners={"tiny": (1, 5000)})
S("an order canceled by self-trade prevention no longer counts as open", "15.4/15.2", TINY_1_5000,
  OPEN(),
  (N("r1", "tiny", "sell", 10, 1000), [acc("r1"), quo(None, 0, 1000, 10)]),
  (N("t1", "tiny", "buy", 10, 1000, tif="IOC"),
   [acc("t1"), can("r1", "stp", 10), can("t1", "ioc", 10), quo(None, 0, None, 0)]),
  (QA("tiny"), [acct("tiny")]),
  (N("r2", "tiny", "sell", 10, 1000), [acc("r2"), quo(None, 0, 1000, 10)]),
  (N("r3", "tiny", "sell", 10, 1005), [rej("r3", "order_limit")]))

TINY_5_30 = cfg([ALFA, BRVO], owners={"tiny": (5, 30)})
S("parked stops count in the open quantity used by the position limit", "15.3/11.1", TINY_5_30,
  OPEN(),
  (N("st1", "tiny", "buy", 20, None, kind="stop", stop_price=1010), [acc("st1")]),
  (N("b1", "tiny", "buy", 20, 990), [rej("b1", "position_limit")]),
  (N("b2", "tiny", "buy", 10, 990), [acc("b2"), quo(990, 10, None, 0)]),
  (QA("tiny"), [acct("tiny", open_orders=2, open_buy={"ALFA": 30})]),
  (C("st1"), [can("st1", "user", 20)]),
  (N("b3", "tiny", "buy", 20, 990), [acc("b3"), quo(990, 30, None, 0)]))

S("an amendment that increases the quantity is tested against the position limit", "13.1(7)/15.3", TINY_5_30,
  OPEN(),
  (N("b1", "tiny", "buy", 20, 990), [acc("b1"), quo(990, 20, None, 0)]),
  (A("b1", qty=40), [rej("b1", "position_limit")]),
  (A("b1", qty=30), [am("b1", 30, 990, "lost"), quo(990, 30, None, 0)]),
  (QA("tiny"), [acct("tiny", open_orders=1, open_buy={"ALFA": 30})]))

S("position limit: position plus open quantity on the same side, all order kinds", "15.3", TINY_5_30,
  OPEN(),
  N("a1", "ann", "sell", 20, 1000),
  (N("t1", "tiny", "buy", 20, 1000), [acc("t1"), tr(1000, 20, "a1", "t1"), quo(None, 0, None, 0)]),
  (N("t2", "tiny", "buy", 20, 990), [rej("t2", "position_limit")]),
  (N("t3", "tiny", "sell", 50, 1010), [acc("t3"), quo(None, 0, 1010, 50)]),
  (N("t4", "tiny", "sell", 10, 1010), [rej("t4", "position_limit")]),
  (N("t5", "tiny", "sell", 10, None, kind="market", tif="IOC"), [rej("t5", "position_limit")]),
  (N("t6", "tiny", "buy", 10, 990), [acc("t6"), quo(990, 10, 1010, 50)]),
  (QA("tiny"), [acct("tiny", {"ALFA": 20}, -20000, 0, 20000, 2, {"ALFA": 10}, {"ALFA": 50})]))

TINY_2_5000 = cfg([ALFA, BRVO], owners={"tiny": (2, 5000)})
S("the open-order limit counts parked stops and does not apply to IOC/FOK orders", "15.2/6.1(10)", TINY_2_5000,
  OPEN(),
  N("o1", "tiny", "buy", 10, 990),
  N("st1", "tiny", "buy", 10, None, kind="stop", stop_price=1010),
  (N("o2", "tiny", "buy", 10, 990, tif="DAY"), [rej("o2", "order_limit")]),
  (N("o3", "tiny", "buy", 10, None, kind="stop", stop_price=1020), [rej("o3", "order_limit")]),
  (N("o4", "tiny", "buy", 10, 990, tif="IOC"), [acc("o4"), can("o4", "ioc", 10)]),
  (N("o5", "tiny", "buy", 10, None, kind="market", tif="FOK"), [acc("o5"), can("o5", "fok", 10)]))

# ---- section 16: fees --------------------------------------------------------------------------------
TIERS = cfg([ALFA, BRVO], tiers=[{"from": 0, "maker_bps": 10, "taker_bps": 30},
                                 {"from": 20000, "maker_bps": 0, "taker_bps": 20}])
S("the fee tier is decided by the volume before each trade", "16.2", TIERS,
  OPEN(),
  N("a1", "ann", "sell", 10, 1000),
  N("a2", "ann", "sell", 10, 1005),
  N("a3", "ann", "sell", 10, 1010),
  (N("b1", "bob", "buy", 30, 1010),
   [acc("b1"), tr(1000, 10, "a1", "b1", 10, 30), tr(1005, 10, "a2", "b1", 10, 30),
    tr(1010, 10, "a3", "b1", 0, 20), quo(None, 0, None, 0)]),
  (QA("bob"), [acct("bob", {"ALFA": 30}, -30230, 80, 30150)]),
  (QA("ann"), [acct("ann", {"ALFA": -30}, 30130, 20, 30150)]))

REBATE = cfg([ALFA, BRVO], tiers=[{"from": 0, "maker_bps": -5, "taker_bps": 25}])
S("fees round half away from zero, rebates included", "16.3", REBATE,
  OPEN("BRVO"),
  (N("a1", "ann", "sell", 4, 250, "BRVO"), [acc("a1"), quo(None, 0, 250, 4, "BRVO")]),
  (N("b1", "bob", "buy", 4, 250, "BRVO"),
   [acc("b1"), tr(250, 4, "a1", "b1", -1, 3, "BRVO"), quo(None, 0, None, 0, "BRVO")]),
  (QA("ann"), [acct("ann", {"BRVO": -4}, 1001, -1, 1000)]),
  (QA("bob"), [acct("bob", {"BRVO": 4}, -1003, 3, 1000)]))

# ---- section 17: market data ----------------------------------------------------------------------------
S("day statistics: vwap rounds down; they survive the close and reset when the next day starts", "17.4", ZERO,
  OPEN(),
  N("a1", "ann", "sell", 10, 1000),
  N("b1", "bob", "buy", 10, 1000),
  N("a2", "ann", "sell", 30, 1005),
  N("b2", "bob", "buy", 30, 1005),
  (QS("ALFA"), [stats("ALFA", 1005, 1000, 1005, 1000, 40, 2, 1003)]),
  (PH("ALFA", "closed"), [ph("ALFA", "closed")]),
  (QS("ALFA"), [stats("ALFA", 1005, 1000, 1005, 1000, 40, 2, 1003)]),
  (PH("ALFA", "call"), [ph("ALFA", "call"), ind(None, 0)]),
  (QS("ALFA"), [stats("ALFA", 1005, None, None, None, 0, 0, None)]))

S("publication memories are emptied when an instrument leaves the phase; bad transitions", "17.2/5.2", ZERO,
  (PH("ALFA", "call"), [ph("ALFA", "call"), ind(None, 0)]),
  (PH("ALFA", "continuous"), [unc(None, 0), ph("ALFA", "continuous"), quo(None, 0, None, 0)]),
  (PH("ALFA", "call"), [ph("ALFA", "call"), ind(None, 0)]),
  (PH("ALFA", "continuous"), [unc(None, 0), ph("ALFA", "continuous"), quo(None, 0, None, 0)]),
  (PH("ALFA", "halted"), [ph("ALFA", "halted")]),
  (PH("ALFA", "continuous"), [rej(None, "bad_transition")]),
  (PH("ALFA", "halted"), [rej(None, "bad_transition")]),
  (PH("ZZZZ", "call"), [rej(None, "unknown_symbol")]),
  (PH("ALFA", "call"), [ph("ALFA", "call"), ind(None, 0)]),
  (PH("ALFA", "closed"), [unc(None, 0), ph("ALFA", "closed")]),
  (PH("ALFA", "continuous"), [rej(None, "bad_transition")]))

BRVO_FIRST = cfg([BRVO, ALFA])
S("market data is published per instrument in configuration order", "17.2/1.4", BRVO_FIRST,
  (PH("ALFA", "call"), [ph("ALFA", "call"), ind(None, 0, "ALFA")]),
  (PH("BRVO", "call"), [ph("BRVO", "call"), ind(None, 0, "BRVO")]),
  N("b1", "ann", "buy", 10, 1000),
  (N("s1", "bob", "sell", 10, 1000), [acc("s1"), ind(1000, 10, "ALFA")]),
  N("b2", "ann", "buy", 5, 250, "BRVO"),
  (N("s2", "bob", "sell", 5, 250, "BRVO"), [acc("s2"), ind(250, 5, "BRVO")]),
  (PH("BRVO", "continuous"), [atr(250, 5, "b2", "s2", sym="BRVO"), unc(250, 5, "BRVO"),
                             ph("BRVO", "continuous"), quo(None, 0, None, 0, "BRVO")]),
  (PH("ALFA", "continuous"), [atr(1000, 10, "b1", "s1"), unc(1000, 10), ph("ALFA", "continuous"),
                             quo(None, 0, None, 0)]),
  (N("x1", "cyd", "buy", 10, 990), [acc("x1"), quo(990, 10, None, 0)]),
  (N("x2", "cyd", "buy", 5, 249, "BRVO"), [acc("x2"), quo(249, 5, None, 0, "BRVO")]),
  (MC("cyd"), [can("x1", "mass", 10), can("x2", "mass", 5), quo(None, 0, None, 0, "BRVO"),
               quo(None, 0, None, 0, "ALFA")]))

S("queries: unknown owners and symbols, a fresh venue", "17.3/16.6", ZERO,
  (QA("ghost"), [acct("ghost")]),
  (QB("ZZZZ"), [rej(None, "unknown_symbol")]),
  (QS("ZZZZ"), [rej(None, "unknown_symbol")]),
  (QB("ALFA"), [book("ALFA", "closed", [], [], [], None)]),
  (QS("BRVO"), [stats("BRVO", None, None, None, None, 0, 0, None)]),
  (C("nope"), [rej("nope", "unknown_order")]),
  (A("nope", qty=10), [rej("nope", "unknown_order")]),
  (N("o1", "ann", "buy", 10, 1000), [rej("o1", "market_closed")]))

# ---- more interactions between rules ---------------------------------------------------------------------
S("an activated stop can trade with the remainder of the order that triggered it", "11.4/8.4", ZERO,
  OPEN(),
  (N("a1", "ann", "sell", 10, 1000), [acc("a1"), quo(None, 0, 1000, 10)]),
  (N("st", "bob", "sell", 10, None, kind="stop", stop_price=1000), [acc("st")]),
  (N("b1", "cyd", "buy", 30, 1000),
   [acc("b1"), tr(1000, 10, "a1", "b1"), trig("st"), tr(1000, 10, "b1", "st"), quo(1000, 10, None, 0)]))

S("the band cap of an activated stop comes from the reference price at its activation", "11.4/8.1", ZERO,
  OPEN(),
  N("x1", "ann", "sell", 10, 1100),
  N("y1", "bob", "buy", 10, 1100),
  N("a4", "ann", "sell", 10, 1200),
  N("x2", "ann", "sell", 10, 1000),
  N("y2", "bob", "buy", 10, 1000),
  N("a1", "ann", "sell", 10, 1005),
  N("a2", "ann", "sell", 10, 1050),
  N("a3", "ann", "sell", 10, 1100),
  (N("st", "cyd", "buy", 10, None, kind="stop", stop_price=1005), [acc("st")]),
  (N("m1", "dee", "buy", 30, 1100),
   [acc("m1"), tr(1005, 10, "a1", "m1"), tr(1050, 10, "a2", "m1"), tr(1100, 10, "a3", "m1"),
    trig("st"), tr(1200, 10, "a4", "st"), quo(None, 0, None, 0)]))

S("an iceberg that does not trade in an uncross keeps its displayed slice", "14.4", ZERO,
  OPEN(),
  N("i1", "ann", "sell", 60, 1010, display=20),
  N("t0", "bob", "buy", 10, 1010, tif="IOC"),
  (PH("ALFA", "call"), [ph("ALFA", "call"), ind(None, 0)]),
  (N("b1", "cyd", "buy", 10, 1000), [acc("b1")]),
  (N("s1", "dee", "sell", 10, 1000), [acc("s1"), ind(1000, 10)]),
  (PH("ALFA", "continuous"), [atr(1000, 10, "b1", "s1"), unc(1000, 10), ph("ALFA", "continuous"),
                             quo(None, 0, 1010, 10)]))

S("the uncross price does not trigger stops when the call ends in closed", "5.4(5)/14.7", ZERO,
  PH("ALFA", "call"),
  (N("st", "cyd", "buy", 10, None, kind="stop", stop_price=1000), [acc("st")]),
  N("b1", "ann", "buy", 10, 1000),
  (N("s1", "bob", "sell", 10, 1000), [acc("s1"), ind(1000, 10)]),
  (PH("ALFA", "closed"), [atr(1000, 10, "b1", "s1"), unc(1000, 10), ph("ALFA", "closed")]),
  (QB("ALFA"), [book("ALFA", "closed", [], [], ["st"], 1000)]),
  (QS("ALFA"), [stats("ALFA", 1000, 1000, 1000, 1000, 10, 1, 1000)]))

S("the position limit counts the hidden reserve of resting icebergs", "15.3", TINY_5_30,
  OPEN(),
  (N("i1", "tiny", "buy", 30, 990, display=10), [acc("i1"), quo(990, 10, None, 0)]),
  (N("b2", "tiny", "buy", 10, 990), [rej("b2", "position_limit")]),
  (QA("tiny"), [acct("tiny", open_orders=1, open_buy={"ALFA": 30})]))

S("an iceberg canceled by self-trade prevention reports its whole remaining quantity; last slice", "9.1/10.3/4", ZERO,
  OPEN(),
  (N("i1", "ann", "sell", 50, 1000, display=20), [acc("i1"), quo(None, 0, 1000, 20)]),
  (N("t1", "bob", "buy", 40, 1000, tif="IOC"),
   [acc("t1"), tr(1000, 20, "i1", "t1"), tr(1000, 20, "i1", "t1"), quo(None, 0, 1000, 10)]),
  (QB("ALFA"), [book("ALFA", "continuous", [], [[1000, 10, 1]], [], 1000)]),
  (N("i2", "ann", "sell", 60, 1000, display=20), [acc("i2"), quo(None, 0, 1000, 30)]),
  (N("t2", "ann", "buy", 10, 1000, tif="IOC"),
   [acc("t2"), can("i1", "stp", 10), can("i2", "stp", 60), can("t2", "ioc", 10), quo(None, 0, None, 0)]))

S("an uncross executes the better-priced orders first", "14.3/7.1", ZERO,
  PH("ALFA", "call"),
  (N("b1", "ann", "buy", 20, 1000), [acc("b1")]),
  (N("b2", "bob", "buy", 10, 1010), [acc("b2")]),
  (N("s1", "cyd", "sell", 20, 1000), [acc("s1"), ind(1000, 20)]),
  (PH("ALFA", "continuous"), [atr(1000, 10, "b2", "s1"), atr(1000, 10, "b1", "s1"), unc(1000, 20),
                             ph("ALFA", "continuous"), quo(1000, 10, None, 0)]))

S("a halt does not start a new day", "17.4/5.4(3)", ZERO,
  OPEN(),
  N("a1", "ann", "sell", 10, 1000),
  N("b1", "bob", "buy", 10, 1000),
  (PH("ALFA", "halted"), [ph("ALFA", "halted")]),
  (PH("ALFA", "call"), [ph("ALFA", "call"), ind(None, 0)]),
  (QS("ALFA"), [stats("ALFA", 1000, 1000, 1000, 1000, 10, 1, 1000)]),
  (PH("ALFA", "continuous"), [unc(None, 0), ph("ALFA", "continuous"), quo(None, 0, None, 0)]),
  (QS("ALFA"), [stats("ALFA", 1000, 1000, 1000, 1000, 10, 1, 1000)]))

EDGE = cfg([{"symbol": "PEGD", "tick": 1, "lot": 5, "max_qty": 50, "band": 0, "ref_price": 100}],
           owners={"none": (0, 100), "flat": (5, 0)})
S("boundary configurations: a band of 0, an open-order limit of 0, a position limit of 0", "2.1/2.3/6.1", EDGE,
  OPEN("PEGD"),
  (N("a1", "ann", "sell", 10, 101, "PEGD"), [rej("a1", "price_band")]),
  (N("a2", "ann", "sell", 10, 100, "PEGD"), [acc("a2"), quo(None, 0, 100, 10, "PEGD")]),
  (N("n1", "none", "buy", 5, 100, "PEGD"), [rej("n1", "order_limit")]),
  (N("f1", "flat", "buy", 5, 100, "PEGD", tif="IOC"), [rej("f1", "position_limit")]),
  (N("n2", "none", "buy", 5, 100, "PEGD", tif="IOC"),
   [acc("n2"), tr(100, 5, "a2", "n2", sym="PEGD"), quo(None, 0, 100, 5, "PEGD")]),
  (N("n3", "none", "buy", 5, None, "PEGD", kind="market", tif="FOK"),
   [acc("n3"), tr(100, 5, "a2", "n3", sym="PEGD"), quo(None, 0, None, 0, "PEGD")]),
  (QA("none"), [acct("none", {"PEGD": 10}, -1000, 0, 1000, syms=("PEGD",))]))

S("stops triggered by the same trade are activated in acceptance order", "11.3/11.4", ZERO,
  OPEN(),
  (N("a1", "ann", "sell", 10, 1020), [acc("a1"), quo(None, 0, 1020, 10)]),
  N("a2", "ann", "sell", 10, 1030),
  N("a3", "ann", "sell", 10, 1040),
  (N("sa", "bob", "buy", 10, None, kind="stop", stop_price=1020), [acc("sa")]),
  (N("sb", "cyd", "buy", 10, None, kind="stop", stop_price=1010), [acc("sb")]),
  (N("m1", "dee", "buy", 10, 1020, tif="IOC"),
   [acc("m1"), tr(1020, 10, "a1", "m1"), trig("sa"), tr(1030, 10, "a2", "sa"),
    trig("sb"), tr(1040, 10, "a3", "sb"), quo(None, 0, None, 0)]))

S("after an uncross a partly executed price level counts only what is left", "14.3/8.2/14.2", ZERO,
  PH("ALFA", "call"),
  N("s1", "ann", "sell", 30, 1000),
  N("s2", "bob", "sell", 30, 1000),
  (N("b1", "cyd", "buy", 20, 1000), [acc("b1"), ind(1000, 20)]),
  (PH("ALFA", "continuous"), [atr(1000, 20, "b1", "s1"), unc(1000, 20), ph("ALFA", "continuous"),
                             quo(None, 0, 1000, 40)]),
  (N("f1", "dee", "buy", 50, 1000, tif="FOK", stp="CI"), [acc("f1"), can("f1", "fok", 50)]),
  (PH("ALFA", "call"), [ph("ALFA", "call"), ind(None, 0)]),
  (N("b2", "cyd", "buy", 60, 1000), [acc("b2"), ind(1000, 40)]),
  (PH("ALFA", "continuous"), [atr(1000, 10, "b2", "s1"), atr(1000, 30, "b2", "s2"), unc(1000, 40),
                             ph("ALFA", "continuous"), quo(1000, 20, None, 0)]))

S("a price of 0 is a bad price; stops cannot be fill-or-kill", "6.1(5,6)", ZERO,
  OPEN(),
  (N("z1", "ann", "buy", 10, 0), [rej("z1", "bad_price")]),
  (N("z2", "ann", "sell", 10, 0, kind="stop_limit", stop_price=990), [rej("z2", "bad_price")]),
  (N("z3", "ann", "buy", 10, None, kind="stop", stop_price=1010, tif="FOK"), [rej("z3", "bad_tif")]),
  (N("z4", "ann", "sell", 10, 990, kind="stop_limit", stop_price=990, tif="FOK"), [rej("z4", "bad_tif")]))

# ---- section 19: snapshots and fail-over ----------------------------------------------------------------
# RESTORE replaces the venue by Exchange.restore(config, json-round-trip(venue.snapshot())). By rule 19.2
# the events after it are exactly the events the original venue would have returned.
RESTORE = {"type": "$restore"}

S("fail-over: ids stay used up", "19.2/6.1(2)", ZERO,
  OPEN(),
  N("a1", "ann", "sell", 10, 1000),
  N("b1", "bob", "buy", 10, 1000),
  N("c1", "cyd", "buy", 10, 990),
  C("c1"),
  RESTORE,
  (N("a1", "dee", "buy", 10, 990), [rej("a1", "duplicate_id")]),
  (N("c1", "dee", "buy", 10, 990), [rej("c1", "duplicate_id")]),
  (N("d1", "dee", "buy", 10, 990), [acc("d1"), quo(990, 10, None, 0)]))

S("fail-over: the queue order and a half-used iceberg slice are preserved", "19.2/7.1/10", ZERO,
  OPEN(),
  N("i1", "ann", "sell", 60, 1000, display=20),
  N("p1", "bob", "sell", 20, 1000),
  N("t0", "cyd", "buy", 10, 1000, tif="IOC"),
  N("q1", "dee", "sell", 10, 1000),
  A("p1", qty=30),
  RESTORE,
  (QB("ALFA"), [book("ALFA", "continuous", [], [[1000, 50, 3]], [], 1000)]),
  (N("t1", "cyd", "buy", 50, 1000, tif="IOC"),
   [acc("t1"), tr(1000, 10, "i1", "t1"), tr(1000, 10, "q1", "t1"), tr(1000, 30, "p1", "t1"),
    quo(None, 0, 1000, 20)]))

S("fail-over: nothing is published again and nothing published is forgotten", "19.2/17.2", ZERO,
  OPEN(),
  (N("b1", "ann", "buy", 10, 990), [acc("b1"), quo(990, 10, None, 0)]),
  RESTORE,
  (N("b2", "ann", "buy", 10, 985), [acc("b2")]),
  (PH("ALFA", "call"), [ph("ALFA", "call"), ind(None, 0)]),
  RESTORE,
  (N("b3", "ann", "buy", 10, 980), [acc("b3")]),
  (N("s1", "bob", "sell", 10, 990), [acc("s1"), ind(990, 10)]),
  RESTORE,
  (N("b4", "ann", "buy", 10, 975), [acc("b4")]),
  (PH("ALFA", "continuous"), [atr(990, 10, "b1", "s1"), unc(990, 10), ph("ALFA", "continuous"),
                             quo(985, 10, None, 0)]))

S("fail-over: day statistics stay exact", "19.2/17.4", ZERO,
  OPEN(),
  N("a1", "ann", "sell", 10, 1000),
  N("b1", "bob", "buy", 10, 1000),
  N("a2", "ann", "sell", 20, 1005),
  N("b2", "bob", "buy", 20, 1005),
  (QS("ALFA"), [stats("ALFA", 1005, 1000, 1005, 1000, 30, 2, 1003)]),
  RESTORE,
  (QS("ALFA"), [stats("ALFA", 1005, 1000, 1005, 1000, 30, 2, 1003)]),
  N("a3", "ann", "sell", 20, 1000),
  N("b3", "bob", "buy", 20, 1000),
  (QS("ALFA"), [stats("ALFA", 1000, 1000, 1005, 1000, 50, 3, 1002)]))

S("fail-over: acceptance order continues across a restore", "19.2/1.4", ZERO,
  OPEN(),
  N("o1", "ann", "buy", 10, 990, tif="DAY"),
  N("o2", "ann", "buy", 10, 985, tif="DAY"),
  RESTORE,
  N("o3", "ann", "buy", 10, 995, tif="DAY"),
  N("st", "ann", "sell", 10, None, kind="stop", stop_price=950, tif="DAY"),
  (PH("ALFA", "closed"), [can("o1", "expired", 10), can("o2", "expired", 10), can("o3", "expired", 10),
                         can("st", "expired", 10), ph("ALFA", "closed")]))

FAILOVER_FEES = cfg([ALFA, BRVO], tiers=[{"from": 0, "maker_bps": 10, "taker_bps": 30},
                                         {"from": 10000, "maker_bps": 0, "taker_bps": 20}],
                    owners={"tiny": (2, 30)})
S("fail-over: positions, volumes, limits, stops and phases carry over", "19.2", FAILOVER_FEES,
  OPEN(),
  N("a1", "ann", "sell", 10, 1000),
  N("t1", "tiny", "buy", 10, 1000),
  N("st1", "tiny", "buy", 10, None, kind="stop", stop_price=1010),
  N("a2", "ann", "sell", 20, 1010),
  RESTORE,
  (QA("tiny"), [acct("tiny", {"ALFA": 10}, -10030, 30, 10000, 1, {"ALFA": 10})]),
  (N("t2", "tiny", "buy", 20, 990), [rej("t2", "position_limit")]),
  (N("b1", "bob", "buy", 10, 1010),
   [acc("b1"), tr(1010, 10, "a2", "b1", 0, 30), trig("st1"), tr(1010, 10, "a2", "st1", 0, 20),
    quo(None, 0, None, 0)]),
  (PH("ALFA", "halted"), [ph("ALFA", "halted")]),
  RESTORE,
  (N("x1", "bob", "buy", 10, 1000), [rej("x1", "halted")]),
  (QA("tiny"), [acct("tiny", {"ALFA": 20}, -20150, 50, 20100)]))
