"""How fast are differently built (but behaviourally correct) engines on a bench session?

Used to place the throughput bar of rulebook section 20: designs that keep per-command work
independent of the number of open orders must pass with room to spare, designs that scan or
copy the whole book on every command must fail clearly.

usage: python tools/perf_variants.py [session.jsonl.gz] [cap_seconds]
"""
import gzip
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import make_buggy                                          # noqa: E402

VARIANTS = {
    "reference": [],
    "shipped (all deviations)": "SHIPPED",
    "no change stamps (publish recomputed every command)": [
        ("exchange.py", "            if self._published_at.get(symbol) == seen:\n                continue",
         "            if False:\n                continue")],
    "stops scanned linearly on every trade": [
        ("stops.py", "        hit = []\n        buys = self._index.get((symbol, BUY))",
         "        found = [o for o in self._parked.values() if o.symbol == symbol and should_trigger(o.side, o.stop_price, price)]\n"
         "        for o in found:\n            self.remove(o.id)\n        return found\n"
         "        hit = []\n        buys = self._index.get((symbol, BUY))")],
    "level totals summed from the queue when needed": [
        ("auction.py", "    return level.total\n", "    return sum(order.qty for order in level.orders)\n")],
    "open quantity summed over the owner's own orders": [
        ("risk.py",
         "        if side == BUY:\n            worst = position + self._open_qty[(owner, symbol, BUY)] + qty\n        else:\n"
         "            worst = -position + self._open_qty[(owner, symbol, SELL)] + qty\n",
         "        mine = sum(o.qty for o in self.by_owner.get(owner, {}).values() if o.symbol == symbol and o.side == side)\n"
         "        worst = (position if side == BUY else -position) + mine + qty\n"),
        ("exchange.py", "        self.by_owner = {}              # owner -> {id: Order}: the same orders, grouped for mass cancels\n",
         "        self.by_owner = self.risk.by_owner = {}\n")],
    "open quantity summed over ALL open orders": [
        ("risk.py",
         "        if side == BUY:\n            worst = position + self._open_qty[(owner, symbol, BUY)] + qty\n        else:\n"
         "            worst = -position + self._open_qty[(owner, symbol, SELL)] + qty\n",
         "        mine = sum(o.qty for o in self.open_view.values() if o.owner == owner and o.symbol == symbol and o.side == side)\n"
         "        worst = (position if side == BUY else -position) + mine + qty\n"),
        ("exchange.py", "        self.open = {}                  # id -> Order for every open order (resting or parked)\n",
         "        self.open = self.risk.open_view = {}\n")],
    "fill-or-kill tested on a deep copy of the book": [
        ("exchange.py", "        if order.tif == FOK and self.matcher.fillable(book, order, limit, market) < order.qty:",
         "        if order.tif == FOK and __import__('copy').deepcopy(book) and self.matcher.fillable(book, order, limit, market) < order.qty:")],
    "best prices found by sorting all orders on every command": [
        ("exchange.py", "            quote = book.bbo() if phase == CONTINUOUS else None",
         "            sorted(book.bids.orders(), key=lambda o: -o.price); sorted(book.asks.orders(), key=lambda o: o.price)\n"
         "            quote = book.bbo() if phase == CONTINUOUS else None"),
        ("exchange.py", "            if self._published_at.get(symbol) == seen:\n                continue",
         "            if False:\n                continue")],
    "independent model (tools/alt_model.py)": "ALT",
}

RUNNER = r'''
import gzip, json, sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
from harborx import Exchange
config = json.load(open(sys.argv[3]))
cmds = [json.loads(line) for line in gzip.open(sys.argv[2], "rt")]
venue = Exchange(config)
t = time.perf_counter()
for c in cmds:
    venue.process(c)
print(time.perf_counter() - t)
'''


def build(name, edits, work):
    out = os.path.join(work, str(abs(hash(name))))
    if edits == "SHIPPED":
        make_buggy.build(out, list(make_buggy.DEVIATIONS))
        return out
    pkg = os.path.join(out, "harborx")
    os.makedirs(out, exist_ok=True)
    if edits == "ALT":
        os.makedirs(pkg, exist_ok=True)
        shutil.copy(os.path.join(HERE, "alt_model.py"), os.path.join(pkg, "__init__.py"))
        return out
    shutil.copytree(make_buggy.REFERENCE, pkg, ignore=shutil.ignore_patterns("__pycache__"))
    for filename, old, new in edits:
        path = os.path.join(pkg, filename)
        text = open(path, encoding="utf-8").read()
        if text.count(old) != 1:
            raise SystemExit("%s: anchor occurs %d times in %s" % (name, text.count(old), filename))
        open(path, "w", encoding="utf-8").write(text.replace(old, new))
    return out


def main():
    session = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "environment", "app", "bench", "session_a.jsonl.gz")
    cap = float(sys.argv[2]) if len(sys.argv) > 2 else 150.0
    config = os.path.join(ROOT, "environment", "app", "bench", "config.json")
    work = tempfile.mkdtemp(prefix="hx_perf_")
    base = None
    for name, edits in VARIANTS.items():
        app = build(name, edits, work)
        try:
            proc = subprocess.run([sys.executable, "-c", RUNNER, app, session, config], capture_output=True,
                                  text=True, timeout=cap)
            seconds = float(proc.stdout.strip().splitlines()[-1]) if proc.returncode == 0 else None
            note = "" if seconds is not None else "  ERROR " + proc.stderr.strip().splitlines()[-1][:80]
        except subprocess.TimeoutExpired:
            seconds, note = None, "  > %.0fs (stopped)" % cap
        if name == "reference":
            base = seconds
        ratio = "%5.1fx" % (seconds / base) if seconds and base else "      "
        print("%-58s %7s %s%s" % (name, "%.1fs" % seconds if seconds else "-", ratio, note))
    shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
