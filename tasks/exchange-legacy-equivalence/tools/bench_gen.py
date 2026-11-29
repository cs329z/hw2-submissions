"""Generator for certification bench sessions: long sessions with deep books.

Sixty members keep thousands of orders open on two instruments; the flow is mostly valid
(this is a throughput workload, not a validation workload) with periodic call auctions, a
close/re-open and occasional mass cancels. The reference engine is used as a shadow while
generating, only to know which orders are open and where the market is.

usage: python tools/bench_gen.py OUT.jsonl.gz SEED [N_COMMANDS]
"""
import gzip
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "solution"))

BENCH_CONFIG = {
    "instruments": [
        {"symbol": "ALFA", "tick": 5, "lot": 10, "max_qty": 500, "band": 1500, "ref_price": 20000},
        {"symbol": "BRVO", "tick": 1, "lot": 1, "max_qty": 300, "band": 200, "ref_price": 3000},
    ],
    "fees": {"tiers": [{"from": 0, "maker_bps": 8, "taker_bps": 25},
                       {"from": 300000000, "maker_bps": 2, "taker_bps": 20},
                       {"from": 1500000000, "maker_bps": -3, "taker_bps": 15}],
             "auction_bps": 6},
    "limits": {"default": {"max_open_orders": 400, "max_position": 400000}},
}
OWNERS = ["m%02d" % i for i in range(60)]


def generate(seed, n_commands=150000):
    from harborx import Exchange
    rng = random.Random(seed)
    eng = Exchange(BENCH_CONFIG)
    insts = {i["symbol"]: i for i in BENCH_CONFIG["instruments"]}
    syms = list(insts)
    cmds = []
    counter = [0]
    pool = []                                   # sample of ids that were open recently

    def send(cmd):
        cmds.append(cmd)
        eng.process(cmd)

    def fresh():
        counter[0] += 1
        return "b%d" % counter[0]

    def ref(sym):
        last = eng.stats[sym].last
        return insts[sym]["ref_price"] if last is None else last

    def far(sym):                               # distance from the market, in ticks: many near, some far
        reach = insts[sym]["band"] // insts[sym]["tick"] - 2
        return min(reach, 1 + int(rng.expovariate(1 / 45.0)))

    def qty(sym, big=False):
        inst = insts[sym]
        top = inst["max_qty"] // inst["lot"]
        return inst["lot"] * rng.randint(1, top if big else max(1, top // 4))

    def passive(sym, in_call=False):
        inst = insts[sym]
        side = rng.choice(["buy", "sell"])
        bid, _, ask, _ = eng.books[sym].bbo()
        anchor = ref(sym)
        if side == "buy":
            base = min(anchor, ask - inst["tick"]) if ask is not None and not in_call else anchor
            price = base - far(sym) * inst["tick"]
        else:
            base = max(anchor, bid + inst["tick"]) if bid is not None and not in_call else anchor
            price = base + far(sym) * inst["tick"]
        cmd = {"type": "new", "id": fresh(), "owner": rng.choice(OWNERS), "symbol": sym, "side": side,
               "kind": "limit", "qty": qty(sym), "price": price, "tif": "DAY" if rng.random() < 0.3 else "GTC"}
        if rng.random() < 0.15 and cmd["qty"] >= 2 * inst["lot"]:
            cmd["display"] = inst["lot"] * rng.randint(1, cmd["qty"] // inst["lot"])
        if rng.random() < 0.05 and not in_call:
            cmd["post_only"] = True
        return cmd

    def aggressive(sym):
        inst = insts[sym]
        side = rng.choice(["buy", "sell"])
        bid, _, ask, _ = eng.books[sym].bbo()
        if side == "buy":
            price = (ask if ask is not None else ref(sym)) + rng.randint(0, 3) * inst["tick"]
        else:
            price = (bid if bid is not None else ref(sym)) - rng.randint(0, 3) * inst["tick"]
        r = rng.random()
        cmd = {"type": "new", "id": fresh(), "owner": rng.choice(OWNERS), "symbol": sym, "side": side,
               "kind": "limit", "qty": qty(sym, big=rng.random() < 0.3), "price": price,
               "tif": "GTC" if r < 0.45 else "IOC" if r < 0.75 else "FOK",
               "stp": rng.choice(["CR", "CI", "CB"])}
        if rng.random() < 0.2:
            cmd.update(kind="market", tif=rng.choice(["IOC", "FOK"]))
            del cmd["price"]
        return cmd

    def stop(sym):
        inst = insts[sym]
        side = rng.choice(["buy", "sell"])
        away = rng.randint(2, 60) * inst["tick"]
        cmd = {"type": "new", "id": fresh(), "owner": rng.choice(OWNERS), "symbol": sym, "side": side,
               "kind": "stop", "qty": qty(sym), "stop_price": ref(sym) + away if side == "buy" else ref(sym) - away,
               "tif": "DAY" if rng.random() < 0.3 else "GTC"}
        if rng.random() < 0.4:
            cmd["kind"] = "stop_limit"
            cmd["price"] = cmd["stop_price"] + (5 if side == "buy" else -5) * inst["tick"]
        return cmd

    def some_id():
        if len(pool) < 50 or rng.random() < 0.002:
            pool[:] = rng.sample(list(eng.open), min(len(eng.open), 3000)) if eng.open else []
        return rng.choice(pool) if pool else "none"

    def amend():
        oid = some_id()
        order = eng.open.get(oid)
        cmd = {"type": "amend", "id": oid, "qty": None, "price": None}
        if order is None or order.price is None:
            cmd["qty"] = 10
            return cmd
        inst = insts[order.symbol]
        r = rng.random()
        if r < 0.5:
            cmd["qty"] = max(inst["lot"], order.qty - inst["lot"] * rng.randint(1, 5))
        elif r < 0.7:
            cmd["qty"] = min(inst["max_qty"], order.qty + inst["lot"] * rng.randint(1, 5))
        else:
            cmd["price"] = order.price + rng.randint(-4, 4) * inst["tick"]
        return cmd

    for sym in syms:
        send({"type": "phase", "symbol": sym, "to": "call"})
    for _ in range(4000):
        send(passive(rng.choice(syms), in_call=True))
    for sym in syms:
        send({"type": "phase", "symbol": sym, "to": "continuous"})

    next_call = 6000
    call_until = {}
    closed_once = False
    while len(cmds) < n_commands:
        n = len(cmds)
        for sym, until in list(call_until.items()):
            if n >= until:
                send({"type": "phase", "symbol": sym, "to": "continuous"})
                del call_until[sym]
        if n >= next_call:
            sym = rng.choice(syms)
            if sym not in call_until and eng.sessions.phase(sym) == "continuous":
                if not closed_once and n > n_commands * 0.55:
                    send({"type": "phase", "symbol": sym, "to": "closed"})
                    send({"type": "phase", "symbol": sym, "to": "call"})
                    closed_once = True
                else:
                    send({"type": "phase", "symbol": sym, "to": "call"})
                call_until[sym] = len(cmds) + rng.randint(250, 450)
            next_call = n + rng.randint(5000, 8000)
        sym = rng.choice(syms)
        in_call = sym in call_until
        r = rng.random()
        if r < 0.53:
            send(passive(sym, in_call))
        elif r < 0.64:
            if in_call:
                cmd = passive(sym, True)                      # during a call: priced around the market, may cross
                cmd["price"] = ref(sym) + rng.randint(-6, 6) * insts[sym]["tick"]
                send(cmd)
            else:
                send(aggressive(sym))
        elif r < 0.72:
            send(stop(sym))
        elif r < 0.86:
            send({"type": "cancel", "id": some_id()})
        elif r < 0.94:
            send(amend())
        elif r < 0.9408:
            send({"type": "mass_cancel", "owner": rng.choice(OWNERS), "symbol": rng.choice(syms + [None])})
        elif r < 0.955:
            what = rng.choice(["book", "stats", "account"])
            send({"type": "query", "what": what, "owner": rng.choice(OWNERS)} if what == "account"
                 else {"type": "query", "what": what, "symbol": sym})
        else:
            send(passive(sym, in_call))
    for sym in syms:
        send({"type": "query", "what": "stats", "symbol": sym})
    return cmds, len(eng.open)


def write(path, cmds):
    with gzip.GzipFile(path, "wb", mtime=0) as raw:
        raw.write(("\n".join(json.dumps(c, separators=(",", ":")) for c in cmds) + "\n").encode("utf-8"))


if __name__ == "__main__":
    out, seed = sys.argv[1], int(sys.argv[2])
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 150000
    commands, open_at_end = generate(seed, n)
    write(out, commands)
    print("wrote %s: %d commands, %d bytes, %d orders open at the end" % (out, len(commands), os.path.getsize(out), open_at_end))
