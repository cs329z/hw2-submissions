"""Random command-log generator for conformance testing.

A log is generated against a live engine (the reference) only to know which ids are
open and where prices are, so that commands are interesting; the expected outputs are
recorded separately. Small instruments, few owners and tight limits keep the logs dense
in interactions (self-trades, limit rejections, stop cascades, auctions, tier changes).
"""
import copy
import json
import random

FUZZ_CONFIGS = [
    {   # A: two instruments, tight limits, low tier thresholds, maker rebate at the top
        "instruments": [
            {"symbol": "ALFA", "tick": 5, "lot": 10, "max_qty": 400, "band": 20, "ref_price": 1000},
            {"symbol": "BRVO", "tick": 1, "lot": 1, "max_qty": 60, "band": 4, "ref_price": 250},
        ],
        "fees": {"tiers": [{"from": 0, "maker_bps": 10, "taker_bps": 30},
                           {"from": 60000, "maker_bps": 0, "taker_bps": 25},
                           {"from": 250000, "maker_bps": -5, "taker_bps": 20}],
                 "auction_bps": 7},
        "limits": {"default": {"max_open_orders": 6, "max_position": 200},
                   "owners": {"ann": {"max_open_orders": 5, "max_position": 150},
                              "bob": {"max_open_orders": 9, "max_position": 400},
                              "cyd": {"max_open_orders": 12, "max_position": 60}}},
    },
    {   # B: one instrument, rebate in the first tier, no auction fee
        "instruments": [
            {"symbol": "BRVO", "tick": 1, "lot": 2, "max_qty": 80, "band": 5, "ref_price": 250},
        ],
        "fees": {"tiers": [{"from": 0, "maker_bps": -10, "taker_bps": 35},
                           {"from": 30000, "maker_bps": -25, "taker_bps": 30}],
                 "auction_bps": 0},
        "limits": {"default": {"max_open_orders": 7, "max_position": 120}},
    },
    {   # C: three instruments, generous limits for one owner
        "instruments": [
            {"symbol": "CHRL", "tick": 10, "lot": 5, "max_qty": 200, "band": 60, "ref_price": 2000},
            {"symbol": "ALFA", "tick": 5, "lot": 10, "max_qty": 300, "band": 25, "ref_price": 1000},
            {"symbol": "BRVO", "tick": 2, "lot": 1, "max_qty": 40, "band": 12, "ref_price": 250},
        ],
        "fees": {"tiers": [{"from": 0, "maker_bps": 15, "taker_bps": 45},
                           {"from": 100000, "maker_bps": 5, "taker_bps": 25}],
                 "auction_bps": 20},
        "limits": {"default": {"max_open_orders": 8, "max_position": 250},
                   "owners": {"dee": {"max_open_orders": 30, "max_position": 2000},
                              "ann": {"max_open_orders": 3, "max_position": 90}}},
    },
    {   # D: boundary values allowed by rulebook section 2 (band 0, limits of 0, a single rebate tier)
        "instruments": [
            {"symbol": "PEGD", "tick": 1, "lot": 5, "max_qty": 50, "band": 0, "ref_price": 100},
            {"symbol": "ALFA", "tick": 5, "lot": 10, "max_qty": 10, "band": 15, "ref_price": 1000},
        ],
        "fees": {"tiers": [{"from": 0, "maker_bps": -20, "taker_bps": 20}], "auction_bps": 0},
        "limits": {"default": {"max_open_orders": 4, "max_position": 60},
                   "owners": {"ann": {"max_open_orders": 0, "max_position": 100},
                              "cyd": {"max_open_orders": 5, "max_position": 0}}},
    },
]

OWNERS = ["ann", "bob", "cyd", "dee"]
RESTORE = "$restore"        # pseudo-command handled by the test driver, never passed to process()
PHASE_MOVES = {
    "closed": [("call", 9), ("continuous", 1)],
    "call": [("continuous", 16), ("closed", 3), ("halted", 1)],
    "continuous": [("call", 9), ("halted", 4), ("closed", 5), ("continuous", 1)],
    "halted": [("call", 12), ("closed", 4), ("continuous", 2)],
}


def _pick(rng, weighted):
    total = sum(w for _, w in weighted)
    x = rng.uniform(0, total)
    for value, w in weighted:
        x -= w
        if x <= 0:
            return value
    return weighted[-1][0]


def gen_log(seed, config, engine_cls, length=170):
    rng = random.Random(seed)
    eng = engine_cls(config)
    insts = {i["symbol"]: i for i in config["instruments"]}
    syms = list(insts)
    cmds = []
    counter = [0]
    seen_ids = []

    def send(cmd):
        cmds.append(cmd)
        eng.process(cmd)

    def fresh_id():
        counter[0] += 1
        return "o%d" % counter[0]

    def ref(sym):
        last = eng.stats[sym].last
        return insts[sym]["ref_price"] if last is None else last

    def a_qty(sym):
        inst = insts[sym]
        r = rng.random()
        if r < 0.04:
            return rng.choice([0, -inst["lot"], inst["max_qty"] + inst["lot"], inst["lot"] * 3 + 1 if inst["lot"] > 1 else 0])
        top = max(1, min(inst["max_qty"] // inst["lot"], 12))
        if r < 0.5:
            return inst["lot"] * rng.randint(1, max(1, top // 3))
        return inst["lot"] * rng.randint(1, top)

    def a_price(sym, side=None):
        inst = insts[sym]
        tick, band = inst["tick"], inst["band"]
        r = rng.random()
        if r < 0.03:
            return ref(sym) + 1 if tick > 1 else -ref(sym)                  # off tick / not positive
        if r < 0.07:
            return ref(sym) + rng.choice([-1, 1]) * band                    # exactly on the band edge
        if r < 0.12:
            return ref(sym) + rng.choice([-1, 1]) * (band // tick + rng.randint(1, 3)) * tick
        if band < tick and rng.random() < 0.7:
            return ref(sym)                                                 # the only acceptable price
        bid, _, ask, _ = eng.books[sym].bbo()
        reach = max(1, band // tick)
        if side == "buy" and ask is not None and rng.random() < 0.45:
            return ask + rng.randint(0, 2) * tick
        if side == "sell" and bid is not None and rng.random() < 0.45:
            return bid - rng.randint(0, 2) * tick
        if side == "buy":
            return ref(sym) - rng.randint(0, reach) * tick + (tick if rng.random() < 0.2 else 0)
        if side == "sell":
            return ref(sym) + rng.randint(0, reach) * tick - (tick if rng.random() < 0.2 else 0)
        return ref(sym) + rng.randint(-reach, reach) * tick

    def new_order():
        sym = rng.choice(syms) if rng.random() > 0.01 else "ZZZZ"
        if sym == "ZZZZ":
            return {"type": "new", "id": fresh_id(), "owner": rng.choice(OWNERS), "symbol": sym, "side": "buy",
                    "kind": "limit", "qty": 10, "price": 100}
        tradable = [x for x in syms if eng.sessions.phase(x) in ("call", "continuous")]
        if tradable and rng.random() < 0.93:
            sym = rng.choice(tradable)
        inst = insts[sym]
        in_call = eng.sessions.phase(sym) == "call"
        kind = _pick(rng, [("limit", 62), ("market", 2 if in_call else 13), ("stop", 12), ("stop_limit", 12)])
        side = rng.choice(["buy", "sell"])
        cmd = {"type": "new", "id": fresh_id(), "owner": rng.choice(OWNERS), "symbol": sym, "side": side,
               "kind": kind, "qty": a_qty(sym)}
        if rng.random() < 0.035 and seen_ids:
            cmd["id"] = rng.choice(seen_ids)
        if kind in ("limit", "stop_limit"):
            cmd["price"] = a_price(sym, side)
        if kind in ("stop", "stop_limit"):
            away = rng.randint(1, 4) * inst["tick"]
            if rng.random() < 0.12:
                away = -rng.randint(0, 2) * inst["tick"]                    # may trigger at once / off by one
            cmd["stop_price"] = ref(sym) + away if side == "buy" else ref(sym) - away
            if rng.random() < 0.03 and inst["tick"] > 1:
                cmd["stop_price"] += 1
            if kind == "stop_limit" and rng.random() < 0.7:
                cmd["price"] = cmd["stop_price"] + rng.randint(-1, 3) * inst["tick"] * (1 if side == "buy" else -1)
        if kind == "limit":
            cmd["tif"] = _pick(rng, [("GTC", 44), ("DAY", 24), ("IOC", 2 if in_call else 14), ("FOK", 2 if in_call else 18)])
        elif kind == "market":
            cmd["tif"] = _pick(rng, [("IOC", 55), ("FOK", 40), ("GTC", 5)])
        else:
            cmd["tif"] = _pick(rng, [("GTC", 55), ("DAY", 40), ("IOC", 5)])
        restable = kind == "limit" and cmd["tif"] in ("GTC", "DAY")
        if rng.random() < ((0.03 if in_call else 0.14) if restable else 0.015):
            cmd["post_only"] = True
        if rng.random() < (0.30 if restable else 0.015) and cmd["qty"] > 0:
            lots = max(1, cmd["qty"] // inst["lot"])
            cmd["display"] = inst["lot"] * rng.randint(1, lots)
            if rng.random() < 0.05:
                cmd["display"] = rng.choice([0, cmd["qty"] + inst["lot"], cmd["display"] + (1 if inst["lot"] > 1 else 0)])
        if rng.random() < 0.55:
            cmd["stp"] = rng.choice(["CR", "CI", "CB"])
        if cmd["tif"] == "GTC" and rng.random() < 0.4:
            del cmd["tif"]                                  # the default
        seen_ids.append(cmd["id"])
        return cmd

    def some_open_id(want_resting=None):
        pool = list(eng.open.values())
        if want_resting is True:
            pool = [o for o in pool if o.state == "resting"]
        if pool and rng.random() > 0.08:
            return rng.choice(pool).id
        if seen_ids and rng.random() < 0.8:
            return rng.choice(seen_ids)
        return "nope"

    def amend():
        oid = some_open_id(want_resting=rng.random() < 0.9)
        order = eng.open.get(oid)
        cmd = {"type": "amend", "id": oid, "qty": None, "price": None}
        sym = order.symbol if order else rng.choice(syms)
        inst = insts[sym]
        cur_qty = order.qty if order else inst["lot"] * 3
        cur_price = order.price if order and order.price else ref(sym)
        r = rng.random()
        if r < 0.45:
            cmd["qty"] = max(inst["lot"], cur_qty - inst["lot"] * rng.randint(1, 4)) if rng.random() < 0.85 else a_qty(sym)
        elif r < 0.65:
            cmd["qty"] = cur_qty + inst["lot"] * rng.randint(1, 5)
        elif r < 0.9:
            cmd["price"] = cur_price + rng.randint(-3, 3) * inst["tick"] if rng.random() < 0.85 else a_price(sym)
            if rng.random() < 0.4:
                cmd["qty"] = max(inst["lot"], cur_qty + inst["lot"] * rng.randint(-2, 2))
        else:
            cmd["qty"], cmd["price"] = cur_qty, cur_price
        if inst["lot"] > 1 and rng.random() < 0.05:
            cmd["qty"] = cur_qty + rng.choice([-1, 1, inst["lot"] // 2])
        return cmd

    def fok_into_own_level():
        """A fill-or-kill aimed at a price level where the sender itself has an order resting."""
        live = [x for x in syms if eng.sessions.phase(x) == "continuous"]
        rng.shuffle(live)
        for sym in live:
            book = eng.books[sym]
            for side, own_side in (("buy", book.asks), ("sell", book.bids)):
                level = own_side.best()
                if level is None or len(level.orders) < 2:
                    continue
                owner = rng.choice(level.orders[1:]).owner
                inst = insts[sym]
                ahead = sum(o.displayed for o in level.orders if o.owner != owner)
                qty = max(inst["lot"], min(inst["max_qty"], ahead + inst["lot"] * rng.randint(-1, 2)))
                qty -= qty % inst["lot"]
                return {"type": "new", "id": fresh_id(), "owner": owner, "symbol": sym, "side": side,
                        "kind": "limit", "qty": max(inst["lot"], qty), "price": level.price, "tif": "FOK",
                        "stp": rng.choice(["CI", "CB", "CR"])}
        return None

    def phase_cmd():
        if rng.random() < 0.03:
            return {"type": "phase", "symbol": "ZZZZ", "to": "call"}
        away = [x for x in syms if eng.sessions.phase(x) != "continuous"]
        sym = rng.choice(away) if away and rng.random() < 0.8 else rng.choice(syms)
        return {"type": "phase", "symbol": sym, "to": _pick(rng, PHASE_MOVES[eng.sessions.phase(sym)])}

    def query():
        r = rng.random()
        if r < 0.4:
            return {"type": "query", "what": "book", "symbol": rng.choice(syms)}
        if r < 0.8:
            return {"type": "query", "what": "account", "owner": rng.choice(OWNERS)}
        return {"type": "query", "what": "stats", "symbol": rng.choice(syms)}

    # open every instrument, most of the time through a call with a few orders in it
    for sym in syms:
        send({"type": "phase", "symbol": sym, "to": "call"})
    for _ in range(rng.randint(0, 10)):
        send(new_order())
    for sym in syms:
        if rng.random() < 0.85:
            send({"type": "phase", "symbol": sym, "to": "continuous"})

    restore_at = set(rng.sample(range(8, length), rng.randint(2, 4)))
    while len(cmds) < length:
        if len(cmds) in restore_at:
            cmds.append({"type": RESTORE})          # fail-over point: snapshot, then carry on from a restored venue
            continue
        r = rng.random()
        if r < 0.60:
            send(new_order())
        elif r < 0.69:
            send({"type": "cancel", "id": some_open_id()})
        elif r < 0.81:
            send(amend())
        elif r < 0.83:
            cmd = {"type": "mass_cancel", "owner": rng.choice(OWNERS), "symbol": None}
            if rng.random() < 0.5:
                cmd["symbol"] = rng.choice(syms + ["ZZZZ"] if rng.random() < 0.1 else syms)
            send(cmd)
        elif r < 0.83 + (0.085 if any(eng.sessions.phase(x) != "continuous" for x in syms) else 0.022):
            send(phase_cmd())
        elif r < 0.93:
            send(query())
        elif r < 0.965:
            send(fok_into_own_level() or new_order())
        else:
            send(new_order())

    for sym in syms:
        send({"type": "query", "what": "book", "symbol": sym})
        send({"type": "query", "what": "stats", "symbol": sym})
    for owner in OWNERS:
        send({"type": "query", "what": "account", "owner": owner})
    return cmds


def run_log(engine_cls, config, cmds, fail_over=True):
    """Replay a log. With fail_over, every RESTORE marker replaces the venue by one restored from a
    snapshot that went through JSON; without, markers are skipped. Both must give the same outputs."""
    eng = engine_cls(copy.deepcopy(config))
    out = []
    for c in cmds:
        if c["type"] == RESTORE:
            if fail_over:
                eng = engine_cls.restore(copy.deepcopy(config), json.loads(json.dumps(eng.snapshot())))
            out.append(None)
        else:
            out.append(eng.process(dict(c)))
    return out
