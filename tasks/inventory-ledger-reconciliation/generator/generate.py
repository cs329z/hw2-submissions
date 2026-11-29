"""Generate an inventory-ledger dataset and its intended outcomes.

Usage:
    python3 generator/generate.py --seed 7 --out /path/to/dir [--size small|sample]

Writes <out>/data/{opening_stock.csv, export_A.csv, export_B.jsonl, export_C.txt}
and <out>/intended.json (the status of every transaction and the final stock).

How it works:
1. Simulate a valid "main" timeline of receipts, shipments, transfers,
   adjustments and valid voids, tracking stock after every event.
2. Insert trap transactions that must be rejected (they change nothing, so they
   can be placed anywhere without disturbing the simulation), each kind at least
   `min_traps` times, using the stock snapshot at the moment they occur.
3. Add duplicate copies, assign per-system IDs, render codes messily, shuffle
   some rows out of order and write the three export formats.

This simulation is written independently of solution/reconcile.py, so
generator/crosscheck.py can compare the two.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

START = int(datetime(2024, 5, 1, tzinfo=timezone.utc).timestamp())
END = int(datetime(2024, 6, 1, tzinfo=timezone.utc).timestamp())
SYSTEMS = "ABC"
# Legacy behavior, implemented here independently of solution/reconcile.py.
ORDER = "CBA"  # deviation 1: equal timestamps are processed C, B, A
# deviation 2: an adjustment equal to the current stock does not fill backorders
# deviation 3: while short shipments are all-or-nothing, fills are all-or-nothing too
LOCATIONS = ["WH-03", "WH-07", "WH-11", "WH-14", "WH-18"]  # fixed: memos name WH-07, WH-14
ITEMS = [f"SKU-{n:04d}" for n in random.Random(2024).sample(range(1, 60), 15)]


def _t(s):
    return int(datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc).timestamp())


PROBE_KIND = {"adj_fills": "adj", "newest_first": "wh07", "all_or_nothing": "short",
              "void_negative": "void14"}


def pacific_offset(s):
    local = datetime.strptime(s, "%Y-%m-%d %H:%M")
    return 7 if local >= datetime(2024, 3, 10, 2, 0) else 8


def pacific(s):
    """Deviation 4: a memo time written as `s` takes effect at that wall-clock time in
    US Pacific time. 2024 DST starts Sunday March 10 at 02:00 local."""
    local = datetime.strptime(s, "%Y-%m-%d %H:%M")
    offset = 7 if local >= datetime(2024, 3, 10, 2, 0) else 8
    return _t(s) + offset * 3600


# Memo timeline: (effective time, location or None, policy, value). Same data as the
# memos in environment/docs/memos/.
MEMO_TABLE = [
    (pacific("2024-02-15 00:00"), None, "adj_fills", False),
    (pacific("2024-03-01 00:00"), "WH-07", "newest_first", True),
    (pacific("2024-04-01 00:00"), None, "all_or_nothing", True),
    (pacific("2024-04-22 12:00"), None, "adj_fills", True),
    (pacific("2024-05-01 00:00"), "WH-14", "void_negative", True),
    (pacific("2024-05-17 12:00"), None, "all_or_nothing", False),
    (pacific("2024-05-17 12:00"), None, "newest_first", False),
]
DEFAULTS = {"adj_fills": True, "newest_first": False, "all_or_nothing": False,
            "void_negative": False}


def rule(name, ts, loc):
    """Value of a policy at (ts, loc): latest effective memo; at equal effective
    times a memo for this specific location beats a general one."""
    live = [(eff, where is not None, val) for eff, where, pol, val in MEMO_TABLE
            if pol == name and eff <= ts and where in (None, loc)]
    return max(live)[2] if live else DEFAULTS[name]
C_COLS = [("TXN_ID", 10), ("TIMESTAMP", 21), ("TYPE", 12), ("ITEM", 12), ("LOC", 8),
          ("DEST", 8), ("QTY", 9), ("VOIDS", 10)]

SIZES = {
    # main events, locations, items, opening pairs, minimum count per trap kind
    "small": dict(n_main=255, n_loc=5, n_item=15, n_open=25, min_traps=3, dup_rate=0.05),
    "sample": dict(n_main=28, n_loc=3, n_item=4, n_open=5, min_traps=0, dup_rate=0.0),
}
MIX = [("receipt", 35), ("shipment", 30), ("transfer", 15), ("adjustment", 8), ("void", 12)]
TRAP_KINDS = ["insufficient_transfer", "same_location_transfer",
              "void_not_found", "void_of_adjustment", "void_of_void", "void_of_rejected",
              "void_already_voided", "void_before_target", "void_insufficient_stock",
              "tie_transfer_before_receipt"]
SAMPLE_TRAPS = ["insufficient_transfer", "void_of_adjustment"]
# Backorder situations every full-size dataset must contain at least this often.
# (Whether each memo and deviation actually matters is enforced by build_task.py.)
FEATURES = {"backordered_shipments": 12, "queue_of_2_or_more": 3, "backorders_open_at_end": 3}


class Gen:
    def __init__(self, seed: int, size: str, month: int = 5):
        self.r = random.Random(seed)
        self.start = int(datetime(2024, month, 1, tzinfo=timezone.utc).timestamp())
        self.end = int(datetime(2024 + month // 12, month % 12 + 1, 1, tzinfo=timezone.utc).timestamp())
        self.cfg = SIZES[size]
        self.size = size
        self.items = ITEMS[: self.cfg["n_item"]]
        self.locs = LOCATIONS[: self.cfg["n_loc"]]
        self.events: list[dict] = []  # every unique transaction (main + traps)
        self.used_ts: set[int] = set()

    # ---------- main timeline ----------
    def opening(self):
        pairs = self.r.sample([(i, l) for i in self.items for l in self.locs], self.cfg["n_open"])
        self.open_stock = {p: self.r.randint(10, 300) for p in pairs}

    def qty_receipt(self):
        return self.r.randint(1000, 2500) if self.r.random() < 0.08 else self.r.randint(5, 200)

    def new(self, ts, typ, system=None, **kw):
        e = dict(ts=ts, type=typ, system=system or self.r.choice(SYSTEMS), item=None, loc=None,
                 dest=None, qty=None, target=None, status="accepted", trap=None)
        e.update(kw)
        self.used_ts.add(ts)
        self.events.append(e)
        return e

    def main_timeline(self):
        n = self.cfg["n_main"]
        times = self.r.sample(range(self.start + 3600, self.end - 3600), n)
        # Extra activity around memo effective times inside this month, so that
        # reading a memo's exact time and scope matters.
        self.hot, self.edge, self.probes = [], [], []
        for eff, where, pol, _ in MEMO_TABLE:
            # Timing probes: actions this memo changes, placed where UTC, "1h early",
            # "1h late" and the true Pacific start disagree.
            written = eff - (7 if eff >= _t("2024-03-10 10:00") else 8) * 3600
            for a, b in ((written, eff - 3600), (eff - 3600, eff), (eff, eff + 3600)):
                a, b = max(a, self.start + 60), min(b, self.end - 60)
                if b - a > 60:
                    self.probes.append((a, b, PROBE_KIND[pol]))
                    n_probe = 4 if PROBE_KIND[pol] == "void14" else 2
                    times += self.r.sample(range(a, b), min(n_probe, b - a))
        for eff, *_ in MEMO_TABLE:
            if self.start + 7200 < eff < self.end - 7200:
                self.hot.append((eff - 12 * 3600, eff + 12 * 3600))
                times += self.r.sample(range(eff - 12 * 3600, eff + 12 * 3600), 10)
                # and right around it, where UTC vs Pacific (and PST vs PDT) disagree
                times += self.r.sample(range(eff - 9 * 3600, eff + 2 * 3600), 8)
                # the first hour, where PST (UTC-8) and PDT (UTC-7) readings disagree
                self.edge.append((eff, eff + 3600))
                times += self.r.sample(range(eff, eff + 3600), 5)
        times = sorted(set(times))
        n = len(times)
        self.stock = stock = dict(self.open_stock)
        self.waiting: dict[tuple, list] = {}  # pair -> [[shipment event, units still owed], ...]
        self.feat = Counter()
        self.starved: set = set()  # pairs that get no more stock this month
        self.main, self.snap, self.voided_at = [], [], {}
        kinds, weights = zip(*MIX)
        tie_voids = 0
        for j, ts in enumerate(times):
            probe = [k for a, b, k in self.probes if a <= ts < b]
            if probe:
                e = self._probe_event(ts, self.r.choice(probe))
                if e is not None:
                    self.main.append(e)
                    self.snap.append(dict(stock))
                    continue
            typ = self.r.choices(kinds, weights)[0]
            if any(a <= ts < b for a, b in self.edge):
                # make the first hour of a memo count: an action that memo changes
                if rule("void_negative", ts, "WH-14") and self.r.random() < 0.6:
                    typ = "void"
                elif self.r.random() < 0.6:
                    typ = "shipment"
            leftover = [k for k, v in self.waiting.items() if v and self._s1_visible(k, ts)]
            if leftover and any(a <= ts < b for a, b in self.hot) and self.r.random() < 0.5:
                typ = "adjustment"  # recount where stock and a queue were left side by side
            have = [p for p, q in stock.items() if q > 0]
            e = None
            if typ == "shipment":
                if have and self.r.random() < 0.6:  # an ordinary shipment that can be filled
                    p = self.r.choice(have)
                    q = self.r.randint(1, stock[p])
                else:  # a short shipment that will (partly) wait as a backorder
                    waiting_pairs = [k for k, v in self.waiting.items() if v]
                    hot = any(a <= ts < b for a, b in self.hot)
                    if have and (hot or self.r.random() < 0.35):  # short with some stock on hand
                        p = self.r.choice(have)
                    elif waiting_pairs and self.r.random() < 0.55:  # join an existing queue
                        p = self.pick_waiting(waiting_pairs)
                    else:
                        p = (self.r.choice(self.items), self.pick_loc())
                    q = max(0, stock.get(p, 0)) + self.r.randint(1, 40)
                e = self.new(ts, "shipment", item=p[0], loc=p[1], qty=q)
                on_hand = max(0, stock.get(p, 0))
                sent = (q if on_hand >= q else 0) if rule("all_or_nothing", ts, p[1]) \
                    else min(on_hand, q)
                stock[p] = stock.get(p, 0) - sent
                e["sent"] = sent
                if q > sent:
                    self.waiting.setdefault(p, []).append([e, q - sent])
                    self.feat["backordered_shipments"] += 1
                    if len(self.waiting[p]) >= 2:
                        self.feat["queue_of_2_or_more"] += 1
            elif typ == "transfer" and have:
                p = self.r.choice(have)
                dest = self.r.choice([l for l in self.locs if l != p[1]
                                      and (p[0], l) not in self.starved] or [None])
                feed = [(k, src) for k, v in self.waiting.items() if v and k not in self.starved
                        for src in self.locs if src != k[1] and stock.get((k[0], src), 0) > 0]
                if feed and self.r.random() < 0.5:  # send stock to where customers are waiting
                    (item, dest), src = self.r.choice(feed)
                    p = (item, src)
                if dest is None:
                    dest = self.r.choice([l for l in self.locs if l != p[1]])
                    if (p[0], dest) in self.starved:
                        dest = None
            if typ == "transfer" and have and dest is not None:
                e = self.new(ts, "transfer", item=p[0], loc=p[1], dest=dest,
                             qty=self.r.randint(1, stock[p]))
                stock[p] -= e["qty"]
                self._add((p[0], dest), e["qty"], "transfer_in", ts)
            elif typ == "adjustment":
                waiting_pairs = [k for k, v in self.waiting.items() if v]
                # an unchanged recount adds no stock, so it may target any pair
                stocked_queue = [k for k in waiting_pairs if self._s1_visible(k, ts)]
                waiting_pairs = [k for k in waiting_pairs if k not in self.starved]
                q = None
                if stocked_queue and (self.r.random() < 0.3
                                      or any(a <= ts < b for a, b in self.hot)):
                    p = self.r.choice(stocked_queue)  # a recount that finds no change
                    q = stock[p]
                    self.starved.add(p)  # leave it as is to the end of the month
                elif waiting_pairs and self.r.random() < 0.5:
                    p = self.pick_waiting(waiting_pairs)
                elif have and self.r.random() < 0.8:
                    p = self.r.choice(have)
                else:
                    p = (self.r.choice(self.items), self.r.choice(self.locs))
                for _ in range(50):
                    if q is not None or p not in self.starved:
                        break
                    p = (self.r.choice(self.items), self.r.choice(self.locs))
                if q is None:
                    q = max(1, stock.get(p, 0) + self.r.randint(-6, 12))
                    line = self.waiting.get(p)
                    if line and not rule("adj_fills", ts, p[1]) and self.r.random() < 0.6:
                        # memo 1: counted stock is held, so a queue can sit next to enough stock
                        q = max(q, line[0][1] + self.r.randint(0, 15))
                        self.starved.add(p)  # keep it that way until a later recount
                e = self.new(ts, "adjustment", item=p[0], loc=p[1], qty=q)
                if q == stock.get(p, 0):  # deviation 2: unchanged count, nothing happens
                    if self.waiting.get(p) and rule("adj_fills", ts, p[1]):
                        self.feat["unchanged_count_with_queue"] += 1
                elif rule("adj_fills", ts, p[1]):
                    stock[p] = 0
                    self._add(p, e["qty"], "adjustment", ts)
                else:
                    stock[p] = e["qty"]
                    if self.waiting.get(p):
                        self.feat["adjustment_without_fill"] += 1
            elif typ == "void":
                cands = [t for t in self.main if t["type"] in ("receipt", "shipment", "transfer")
                         and id(t) not in self.voided_at and self._reversible(t, ts)
                         and not (t["type"] in ("shipment", "transfer")
                                  and (t["item"], t["loc"]) in self.starved)]
                negative = [t for t in cands if not self._reversible(t, ts, strict=True)]
                if cands:
                    prev = self.main[-1] if self.main else None
                    tie = (tie_voids < 1 and prev in cands and prev["system"] != ORDER[-1]
                           and self._reversible(prev, prev["ts"]) and self.r.random() < 0.5)
                    owed = [t for t in cands if t["type"] == "shipment" and self._owed(t)]
                    refill = [t for t in cands if t["type"] in ("shipment", "transfer")
                              and t.get("sent", t["qty"]) > 0
                              and self.waiting.get((t["item"], t["loc"]))]
                    if tie:
                        t = prev
                    elif negative and self.r.random() < 0.6:  # memo 5: allowed to go negative
                        t = self.r.choice(negative)
                        self.feat["void_made_negative"] += 1
                    elif refill and self.r.random() < 0.4:  # returned units fill a queue
                        t = self.r.choice(refill)
                    elif owed and self.r.random() < 0.35:
                        t = self.r.choice(owed)
                    else:
                        t = self.r.choice(cands)
                    sysm = self.r.choice(ORDER[ORDER.index(t["system"]) + 1:]) if tie else None
                    e = self.new(t["ts"] if tie else ts, "void", system=sysm, target=t)
                    if tie:
                        tie_voids += 1
                        e["note"] = "same_timestamp_valid_void"
                    self._reverse(t, e["ts"])
                    self.voided_at[id(t)] = len(self.main)
            if e is None:  # receipt, or fallback when the chosen type was impossible
                waiting_pairs = [k for k, v in self.waiting.items() if v]
                late = j > 0.85 * n  # leave some backorders open at the end
                below = [k for k, v in stock.items() if v < -1]
                waiting_pairs = [k for k in waiting_pairs if k not in self.starved]
                below = [k for k in below if k not in self.starved]
                if below and self.r.random() < 0.5:  # a receipt that leaves stock negative
                    p = self.r.choice(below)
                    q = self.r.randint(1, -stock[p] - 1)
                elif waiting_pairs and not late and self.r.random() < 0.45:
                    p = self.pick_waiting(waiting_pairs)
                    owed = sum(o for _, o in self.waiting[p])
                    # often less than is owed, so the fill order decides who gets units
                    q = self.r.randint(1, max(1, owed - 1)) if self.r.random() < 0.6 \
                        else self.qty_receipt()
                else:
                    p, q = (self.r.choice(self.items), self.pick_loc()), self.qty_receipt()
                for _ in range(50):
                    if p not in self.starved:
                        break
                    p = (self.r.choice(self.items), self.pick_loc())
                e = self.new(ts, "receipt", item=p[0], loc=p[1], qty=q)
                self._add(p, e["qty"], "receipt", ts)
            self.main.append(e)
            self.snap.append(dict(stock))
        self.final_stock = stock
        self.final_backorders = {id(sh): (sh, owed) for v in self.waiting.values() for sh, owed in v}
        self.feat["backorders_open_at_end"] = len(self.final_backorders)

    def _probe_event(self, ts, kind):
        """An event that a memo starting around `ts` would change; the touched pair then
        gets no more stock, so the difference stays visible in the month's output."""
        r, stock = self.r, self.stock
        waiting = [k for k, v in self.waiting.items() if v]
        if kind == "adj" and waiting:
            p = r.choice(waiting)
            line = self.waiting[p]
            head = line[-1] if rule("newest_first", ts, p[1]) else line[0]
            q = max(stock.get(p, 0) + 1, head[1] + r.randint(0, 10))
            e = self.new(ts, "adjustment", item=p[0], loc=p[1], qty=q)
            if rule("adj_fills", ts, p[1]):
                stock[p] = 0
                self._add(p, q, "adjustment", ts)
            else:
                stock[p] = q
            self.starved.add(p)
            return e
        if kind == "short":
            have = [k for k, v in stock.items() if v > 0 and k not in self.starved]
            if not have:
                return None
            p = r.choice(have)
            return self._short_shipment(ts, p, starve=True)
        if kind == "wh07":
            line_pairs = [k for k in waiting if k[1] == "WH-07" and len(self.waiting[k]) >= 2
                          and k not in self.starved]
            if line_pairs:
                p = r.choice(line_pairs)
                owed = sum(o for _, o in self.waiting[p])
                e = self.new(ts, "receipt", item=p[0], loc=p[1], qty=r.randint(1, max(1, owed - 1)))
                self._add(p, e["qty"], "receipt", ts)
                self.starved.add(p)
                return e
            build = [k for k in waiting if k[1] == "WH-07" and k not in self.starved]
            p = r.choice(build) if build else (r.choice(self.items), "WH-07")
            if p in self.starved:
                return None
            return self._short_shipment(ts, p, starve=False)
        if kind == "void14":
            cands = [t for t in self.main if t["type"] in ("receipt", "transfer")
                     and id(t) not in self.voided_at
                     and (t["loc"] if t["type"] == "receipt" else t["dest"]) == "WH-14"
                     and not self._reversible(t, ts, strict=True) and self._reversible(t, ts)]
            if not cands:  # set one up: units arrive at WH-14, then all ship out
                mine = [t for t in self.main if t.get("v14_setup") and id(t) not in self.voided_at]
                if not mine:
                    p = (r.choice(self.items), "WH-14")
                    e = self.new(ts, "receipt", item=p[0], loc=p[1], qty=r.randint(5, 60))
                    e["v14_setup"] = True
                    self._add(p, e["qty"], "receipt", ts)
                    self.starved.add(p)
                    return e
                p = (mine[-1]["item"], "WH-14")
                if stock.get(p, 0) <= 0:
                    return None
                e = self.new(ts, "shipment", item=p[0], loc=p[1], qty=stock[p])
                e["sent"] = stock[p]
                stock[p] = 0
                return e
            t = r.choice(cands)
            e = self.new(ts, "void", target=t)
            self._reverse(t, ts)
            self.voided_at[id(t)] = len(self.main)
            return e
        return None

    def _short_shipment(self, ts, p, starve):
        stock = self.stock
        q = max(0, stock.get(p, 0)) + self.r.randint(1, 40)
        e = self.new(ts, "shipment", item=p[0], loc=p[1], qty=q)
        on_hand = max(0, stock.get(p, 0))
        sent = (q if on_hand >= q else 0) if rule("all_or_nothing", ts, p[1]) else min(on_hand, q)
        stock[p] = stock.get(p, 0) - sent
        e["sent"] = sent
        self.waiting.setdefault(p, []).append([e, q - sent])
        if starve:
            self.starved.add(p)
        return e

    def _s1_visible(self, k, ts):
        """Would a normal (filling) recount at pair k fill something right now?"""
        line, have = self.waiting.get(k), self.stock.get(k, 0)
        if not line or have <= 0 or not rule("adj_fills", ts, k[1]):
            return False
        head = line[-1] if rule("newest_first", ts, k[1]) else line[0]
        return not rule("all_or_nothing", ts, k[1]) or have >= head[1]

    def pick_waiting(self, pairs):
        """Prefer pairs with longer queues and at WH-07 (memo 2)."""
        w = [len(self.waiting[k]) * (6 if k[1] == "WH-07" else 1) for k in pairs]
        return self.r.choices(pairs, w)[0]

    def pick_loc(self):
        """Locations named in memos get more traffic."""
        weights = [5 if l == "WH-07" else 3 if l == "WH-14" else 1 for l in self.locs]
        return self.r.choices(self.locs, weights)[0]

    def _owed(self, sh):
        return sum(o for s, o in self.waiting.get((sh["item"], sh["loc"]), []) if s is sh)

    def _add(self, p, units, why, ts):
        """Units arrive at pair p: waiting backorders take them first, oldest first
        (newest first where a memo says so)."""
        stock, line = self.stock, self.waiting.get(p, [])
        avail = stock.get(p, 0) + units
        if units <= 0:  # nothing arrived, so nothing triggers filling
            stock[p] = avail
            return
        newest = rule("newest_first", ts, p[1])
        whole = rule("all_or_nothing", ts, p[1])  # deviation 3
        hot = any(a <= ts < b for a, b in self.hot)
        if (p[1] == "WH-07" or hot) and len(line) >= 2 and avail < sum(o for _, o in line):
            # The fill order decides who waits; keep the rest of this queue open to
            # the end of the month so the outcome shows in the output.
            self.starved.add(p)
        while line and avail > 0:
            k = len(line) - 1 if newest else 0
            sh, owed = line[k]
            if whole and avail < owed:
                self.feat["fill_blocked_all_or_nothing"] += 1
                break
            give = min(owed, avail)
            avail -= give
            sh["sent"] += give
            self.feat[f"fill_from_{why}"] += 1
            if newest and len(line) > 1:
                self.feat["newest_first_fill_with_choice"] += 1
            if give < owed:
                line[k][1] = owed - give
                self.feat["partial_fills"] += 1
            else:
                line.pop(k)
        stock[p] = avail

    def _reversible(self, t, ts, strict=False):
        """Can t be voided at time ts? strict=True ignores memo 5 (negative allowed)."""
        if t["type"] == "shipment":
            return True
        lose = (t["item"], t["loc"] if t["type"] == "receipt" else t["dest"])
        if self.stock.get(lose, 0) >= t["qty"]:
            return True
        return not strict and rule("void_negative", ts, lose[1])

    def _reverse(self, t, ts):
        stock = self.stock
        if t["type"] == "receipt":
            stock[(t["item"], t["loc"])] = stock.get((t["item"], t["loc"]), 0) - t["qty"]
        elif t["type"] == "shipment":
            p = (t["item"], t["loc"])
            if self._owed(t):
                self.feat["void_of_backordered_shipment"] += 1
            self.waiting[p] = [w for w in self.waiting.get(p, []) if w[0] is not t]
            self._add(p, t["sent"], "void", ts)
        else:
            stock[(t["item"], t["dest"])] = stock.get((t["item"], t["dest"]), 0) - t["qty"]
            self._add((t["item"], t["loc"]), t["qty"], "void", ts)

    # ---------- traps (always rejected, no effect) ----------
    def gap_ts(self, g):
        """A free timestamp strictly between main events g and g+1."""
        lo, hi = self.main[g]["ts"], self.main[g + 1]["ts"]
        free = [t for t in range(lo + 1, hi) if t not in self.used_ts]
        return self.r.choice(free) if free else None

    def trap(self, kind, g, **kw):
        ts = self.gap_ts(g)
        if ts is None:
            return None
        return self.new(ts, kw.pop("type"), status="rejected", trap=kind, **kw)

    def add_trap(self, kind) -> bool:
        r, last = self.r, len(self.main) - 2
        g = r.randint(0, last)
        st = self.snap[g]
        have = [p for p, q in st.items() if q > 0]
        if kind == "insufficient_transfer":
            p = (r.choice(self.items), r.choice(self.locs))
            dest = r.choice([l for l in self.locs if l != p[1]])
            return bool(self.trap(kind, g, type="transfer", item=p[0], loc=p[1], dest=dest,
                                  qty=max(0, st.get(p, 0)) + r.randint(1, 25)))
        if kind == "same_location_transfer":
            p = r.choice(have)
            return bool(self.trap(kind, g, type="transfer", item=p[0], loc=p[1], dest=p[1],
                                  qty=r.randint(1, st[p])))
        if kind == "void_not_found":
            return bool(self.trap(kind, g, type="void", target=("missing", r.choice(SYSTEMS))))
        if kind in ("void_of_adjustment", "void_of_void"):
            want = "adjustment" if kind == "void_of_adjustment" else "void"
            cands = [i for i, e in enumerate(self.main[:-1]) if e["type"] == want]
            if not cands:
                return False
            i = r.choice(cands)
            return bool(self.trap(kind, r.randint(i, last), type="void", target=self.main[i]))
        if kind == "void_of_rejected":
            cands = [e for e in self.events if e["status"] == "rejected" and e["type"] != "void"
                     and e["ts"] < self.main[last]["ts"]]
            if not cands:
                return False
            t = r.choice(cands)
            g2 = next(k for k in range(len(self.main) - 1) if self.main[k]["ts"] > t["ts"])
            return bool(self.trap(kind, r.randint(g2, last), type="void", target=t))
        if kind == "void_already_voided":
            cands = [(t, v) for t in self.main for k, v in self.voided_at.items() if id(t) == k
                     and v <= last]
            if not cands:
                return False
            t, v = r.choice(cands)
            return bool(self.trap(kind, r.randint(v, last), type="void", target=t))
        if kind == "void_before_target":
            cands = [i for i, e in enumerate(self.main)
                     if e["type"] in ("receipt", "shipment", "transfer") and i >= 1]
            i = r.choice(cands)
            return bool(self.trap(kind, r.randint(0, i - 1), type="void", target=self.main[i]))
        if kind == "void_insufficient_stock":
            opts = []
            for i, t in enumerate(self.main[:-1]):
                if t["type"] not in ("receipt", "transfer"):
                    continue
                lose = (t["item"], t["loc"] if t["type"] == "receipt" else t["dest"])
                stop = min(self.voided_at.get(id(t), last + 1), last + 1)
                opts += [(t, k) for k in range(i, stop) if self.snap[k].get(lose, 0) < t["qty"]]
            if not opts:
                return False
            t, k = r.choice(opts)
            ts = self.gap_ts(k)
            lose_loc = t["loc"] if t["type"] == "receipt" else t["dest"]
            if ts is None or rule("void_negative", ts, lose_loc):  # memo 5 would accept it
                return False
            self.new(ts, "void", status="rejected", trap=kind, target=t)
            return True
        if kind == "void_wh14_before_memo_5":
            # memo 5 starts at 07:00 UTC (midnight Pacific): before that, a void that would
            # make WH-14 negative is still rejected (a UTC reading would accept it)
            eff5 = next(e for e, w, pol, _ in MEMO_TABLE if pol == "void_negative")
            opts = []
            for i, t in enumerate(self.main[:-1]):
                if t["type"] != "receipt" or t["loc"] != "WH-14" or t["ts"] >= eff5:
                    continue
                for k in range(i, last + 1):
                    if self.main[k + 1]["ts"] > eff5:
                        break
                    if self.snap[k].get((t["item"], "WH-14"), 0) < t["qty"] \
                            and self.voided_at.get(id(t), len(self.main)) > k:
                        opts.append((t, k))
            if not opts:
                return False
            t, k = r.choice(opts)
            ts = self.gap_ts(k)
            if ts is None or ts >= eff5:
                return False
            self.new(ts, "void", status="rejected", trap=kind, target=t)
            return True
        if kind == "tie_transfer_before_receipt":
            cands = [j for j, e in enumerate(self.main) if e["type"] == "receipt" and j >= 1
                     and e["system"] != ORDER[0] and not e.get("tied")
                     and sum(x["ts"] == e["ts"] for x in self.events) == 1]
            if not cands:
                return False
            j = r.choice(cands)
            rc = self.main[j]
            before = self.snap[j - 1].get((rc["item"], rc["loc"]), 0)
            rc["tied"] = True
            dest = r.choice([l for l in self.locs if l != rc["loc"]])
            # the transfer's file comes first among equal timestamps, so it runs before
            # the receipt it needs and is short
            first = r.choice(ORDER[:ORDER.index(rc["system"])])
            lo = max(1, before + 1)
            self.new(rc["ts"], "transfer", system=first, item=rc["item"], loc=rc["loc"],
                     dest=dest, qty=r.randint(lo, max(lo, before + rc["qty"])),
                     status="rejected", trap=kind)
            return True
        raise ValueError(kind)

    def traps(self):
        kinds = TRAP_KINDS if self.size != "sample" else SAMPLE_TRAPS
        eff5 = next(e for e, w, pol, _ in MEMO_TABLE if pol == "void_negative")
        if self.size != "sample" and self.start < eff5 < self.end:
            kinds = list(kinds) + ["void_wh14_before_memo_5"]
        for kind in kinds:
            per = self.cfg["min_traps"] if self.size != "sample" else 1
            if kind == "void_wh14_before_memo_5":
                per = 2
            if kind == "tie_transfer_before_receipt":
                per = min(per, 1)  # keep the tie-order deviation rare
            done, tries = 0, 0
            while done < per and tries < 500:
                done += self.add_trap(kind)
                tries += 1
            if done < per and self.size != "sample":  # the sample's traps are best-effort
                raise RuntimeError(f"could not place {per} traps of kind {kind}")

    # ---------- duplicates, IDs, rendering ----------
    def finalize(self):
        r = self.r
        counts = Counter()
        for s in SYSTEMS:
            for n, e in enumerate(sorted((e for e in self.events if e["system"] == s),
                                         key=lambda e: e["ts"]), start=1):
                e["id"] = f"{s}-{n:04d}"
                counts[s] = n
        missing = Counter()
        for e in self.events:
            if isinstance(e["target"], tuple):
                s = e["target"][1]
                missing[s] += 1
                e["target_id"] = f"{s}-{counts[s] + 40 + missing[s]:04d}"
            elif e["target"] is not None:
                e["target_id"] = e["target"]["id"]
        self.rows = [dict(e, copy=False) for e in self.events]
        n_dup = round(self.cfg["dup_rate"] * len(self.events))
        for e in r.sample([e for e in self.events if e["ts"] < self.end - 1200], n_dup):
            d = dict(e, copy=True, ts=min(e["ts"] + r.randint(600, 4 * 86400), self.end - 1))
            if d["qty"] is not None and r.random() < 0.5:
                d["qty"] = d["qty"] + r.randint(1, 30)  # copies may differ; still ignored
            self.rows.append(d)

    def messy(self, code, p=0.3):
        if code is None or self.r.random() >= p:
            return code
        prefix, num = code.split("-")
        n = int(num)
        style = self.r.choice(["lower", "nozero", "extrazero", "space", "mixed"])
        if style == "lower":
            return code.lower()
        if style == "nozero":
            return f"{prefix}-{n}"
        if style == "extrazero":
            return f"{prefix}-{n:0{len(num) + 2}d}"
        if style == "space":
            return f" {code} " if self.r.random() < 0.5 else f"{code} "
        return f"{prefix.capitalize()}-{n:03d}"

    def write(self, out: Path):
        data = out / "data"
        data.mkdir(parents=True, exist_ok=True)
        with (data / "opening_stock.csv").open("w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["item", "location", "quantity"])
            for (i, l), q in sorted(self.open_stock.items()):
                w.writerow([self.messy(i, 0.15), self.messy(l, 0.15), q])

        per_sys = {s: sorted((x for x in self.rows if x["system"] == s), key=lambda x: x["ts"])
                   for s in SYSTEMS}
        for s, rows in per_sys.items():  # move ~12% of rows out of time order
            for _ in range(max(1, len(rows) // 8)):
                if len(rows) > 2:
                    rows.insert(self.r.randrange(len(rows)), rows.pop(self.r.randrange(len(rows))))

        def fields(x):
            return (self.messy(x["id"]), self.messy(x["item"]), self.messy(x["loc"]),
                    self.messy(x["dest"]), self.messy(x.get("target_id")))

        with (data / "export_A.csv").open("w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["txn_id", "timestamp", "type", "item", "location", "destination",
                        "quantity", "target"])
            for x in per_sys["A"]:
                i, it, lo, de, tg = fields(x)
                w.writerow([i, datetime.fromtimestamp(x["ts"], timezone.utc)
                            .strftime("%Y-%m-%dT%H:%M:%SZ"), x["type"], it or "", lo or "",
                            de or "", x["qty"] or "", tg or ""])
        with (data / "export_B.jsonl").open("w") as f:
            for x in per_sys["B"]:
                i, it, lo, de, tg = fields(x)
                rec = {"id": i, "ts": x["ts"], "kind": x["type"]}
                for k, v in (("sku", it), ("loc", lo), ("to", de), ("qty", x["qty"]), ("ref", tg)):
                    if v is not None:
                        rec[k] = v
                f.write(json.dumps(rec) + "\n")
        with (data / "export_C.txt").open("w") as f:
            f.write("".join(n.ljust(w) for n, w in C_COLS).rstrip() + "\n")
            for x in per_sys["C"]:
                i, it, lo, de, tg = (v.strip() if v else v for v in fields(x))
                vals = [i, datetime.fromtimestamp(x["ts"], timezone.utc)
                        .strftime("%m/%d/%Y %H:%M:%S"), x["type"], it or "", lo or "", de or "",
                        f"{x['qty']:,}" if x["qty"] else "", tg or ""]
                f.write("".join(v.ljust(w) for v, (_, w) in zip(vals, C_COLS)).rstrip() + "\n")

        intended = {
            "status": {e["id"]: e["status"] for e in self.events},
            "traps": {e["id"]: e["trap"] for e in self.events if e["trap"]},
            "final_stock": {f"{i},{l}": q for (i, l), q in sorted(self.final_stock.items()) if q > 0},
            "backorders": {sh["id"]: [sh["item"], sh["loc"], owed]
                           for sh, owed in self.final_backorders.values()},
            "features": dict(self.feat),
            "counts": {
                "events": len(self.events), "rows": len(self.rows),
                "duplicates": sum(x["copy"] for x in self.rows),
                "by_type": Counter(e["type"] for e in self.events),
                "traps": Counter(e["trap"] for e in self.events if e["trap"]),
                "same_timestamp_valid_voids": sum(e.get("note") == "same_timestamp_valid_void"
                                                  for e in self.events),
            },
        }
        (out / "intended.json").write_text(json.dumps(intended, indent=1, default=dict))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--size", choices=SIZES, default="small")
    ap.add_argument("--month", type=int, default=5, help="month of 2024 (history uses 2-4)")
    a = ap.parse_args()
    # Re-draw (deterministically) until every backorder situation occurs often enough.
    for attempt in range(200):
        g = Gen(a.seed * 1000 + attempt, a.size, a.month)
        g.opening()
        g.main_timeline()
        if a.size == "sample" or all(g.feat[k] >= v for k, v in FEATURES.items()):
            break
    else:
        raise SystemExit("could not satisfy FEATURES; adjust the generator settings")
    g.traps()
    g.finalize()
    g.write(a.out)
    print(json.dumps(json.loads((a.out / "intended.json").read_text())["counts"], indent=1))


if __name__ == "__main__":
    main()
