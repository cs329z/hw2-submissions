"""Reference reconciler for the inventory ledger task (the oracle).

Usage: python3 reconcile.py <input_dir> <output_dir>

Reproduces the legacy reconciliation system: the manual
(environment/docs/manual.md), every policy memo (environment/docs/memos/) by
effective time and location, and the three undocumented legacy behaviors that the
history reveals (marked DEVIATION). Reads opening_stock.csv, export_A.csv,
export_B.jsonl and export_C.txt from <input_dir> and writes final_stock.csv,
rejected.csv and backorders.csv to <output_dir>. Standard library only.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

TYPES = {"receipt", "shipment", "transfer", "adjustment", "void"}

# Policies as written in the manual (section 6 of manual.md).
BASE = {"adjustment_fills": True, "fill_order": "oldest", "short_shipments": "partial",
        "void_negative_allowed": False}
# Policy memos: (effective time UTC, location or None for all, policy, value).
MEMOS = [
    ("2024-02-15T00:00:00Z", None, "adjustment_fills", False),       # memo 1
    ("2024-03-01T00:00:00Z", "WH-07", "fill_order", "newest"),       # memo 2
    ("2024-04-01T00:00:00Z", None, "short_shipments", "all_or_nothing"),  # memo 3
    ("2024-04-22T12:00:00Z", None, "adjustment_fills", True),        # memo 4
    ("2024-05-01T00:00:00Z", "WH-14", "void_negative_allowed", True),  # memo 5
    ("2024-05-17T12:00:00Z", None, "short_shipments", "partial"),    # memo 6
    ("2024-05-17T12:00:00Z", None, "fill_order", "oldest"),          # memo 6
]
# DEVIATION 4: the legacy scheduler reads memo effective times as US Pacific wall-clock
# time, not UTC as the memos say: UTC-8 (PST) before the DST switch at 2024-03-10
# 02:00 local time, UTC-7 (PDT) after it.
MEMO_CLOCK = "pacific"
PST_HOURS, PDT_HOURS = 8, 7
DST_START_LOCAL = "2024-03-10T02:00:00Z"  # local wall-clock time of the switch
# DEVIATION 1: the legacy system orders equal timestamps C, B, A (manual: A, B, C).
FILE_ORDER = "CBA"
# Same-location transfers are rejected, as the manual says.
SAME_LOCATION_TRANSFER_ACCEPTED = False
# DEVIATION 2: an adjustment whose count equals the current stock is a no-op for the
# legacy system, so it does not fill backorders.
SKIP_UNCHANGED_COUNTS = True
# DEVIATION 3: while short shipments are all-or-nothing (memo 3), the legacy system
# also fills backorders all-or-nothing: the next backorder is filled only if stock
# covers its whole unfilled quantity (memo 3 says fills stay partial).
ALL_OR_NOTHING_FILLS = True
WIDTH = {"A": 4, "B": 4, "C": 4, "SKU": 4, "WH": 2}
CODE_RE = re.compile(r"^\s*([A-Za-z]+)\s*-\s*0*(\d+)\s*$")


def norm(code: str | None) -> str | None:
    """Canonical form of a transaction ID, item or location code."""
    if code is None or not str(code).strip():
        return None
    m = CODE_RE.match(str(code))
    if not m:
        raise ValueError(f"unparseable code: {code!r}")
    prefix, number = m.group(1).upper(), int(m.group(2))
    return f"{prefix}-{number:0{WIDTH.get(prefix, 4)}d}"


def qty(value) -> int | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    return int(str(value).replace(",", "").strip())


def ts_iso(s: str) -> int:
    return int(datetime.strptime(s.strip(), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp())


def memo_time(s: str) -> int:
    """UTC timestamp at which the legacy system applies a memo effective at `s`."""
    wall = ts_iso(s)
    if MEMO_CLOCK == "utc":
        return wall
    hours = PDT_HOURS if wall >= ts_iso(DST_START_LOCAL) else PST_HOURS
    return wall + hours * 3600


def policy(name: str, ts: int, loc: str) -> object:
    """The policy in effect at time ts for location loc: the most recent effective
    memo wins; with equal effective times a location-specific memo wins."""
    best = None
    for eff, where, pol, value in MEMOS:
        if pol != name or memo_time(eff) > ts or (where is not None and where != loc):
            continue
        rank = (memo_time(eff), where is not None)
        if best is None or rank >= best[0]:
            best = (rank, value)
    return BASE[name] if best is None else best[1]


def ts_us(s: str) -> int:
    return int(datetime.strptime(s.strip(), "%m/%d/%Y %H:%M:%S").replace(tzinfo=timezone.utc).timestamp())


def event(system, row, ts, typ, txn, item, loc, dest, q, target):
    typ = typ.strip().lower()
    if typ not in TYPES:
        raise ValueError(f"unknown type {typ!r} in system {system} row {row}")
    return {
        "id": norm(txn), "ts": ts, "type": typ, "item": norm(item), "loc": norm(loc),
        "dest": norm(dest), "qty": qty(q), "target": norm(target),
        "order": (ts, FILE_ORDER.index(system), row),
    }


def read_a(path: Path):
    with path.open(newline="") as f:
        for row, r in enumerate(csv.DictReader(f)):
            yield event("A", row, ts_iso(r["timestamp"]), r["type"], r["txn_id"], r["item"],
                        r["location"], r["destination"], r["quantity"], r["target"])


def read_b(path: Path):
    for row, line in enumerate(l for l in path.read_text().splitlines() if l.strip()):
        r = json.loads(line)
        yield event("B", row, int(r["ts"]), r["kind"], r["id"], r.get("sku"), r.get("loc"),
                    r.get("to"), r.get("qty"), r.get("ref"))


def read_c(path: Path):
    lines = [l for l in path.read_text().splitlines() if l.strip()]
    header, rows = lines[0], lines[1:]
    names = ["TXN_ID", "TIMESTAMP", "TYPE", "ITEM", "LOC", "DEST", "QTY", "VOIDS"]
    starts = [header.index(n) for n in names] + [None]
    for row, line in enumerate(rows):
        f = {n: line[starts[i]:starts[i + 1]].strip() for i, n in enumerate(names)}
        yield event("C", row, ts_us(f["TIMESTAMP"]), f["TYPE"], f["TXN_ID"], f["ITEM"],
                    f["LOC"], f["DEST"], f["QTY"], f["VOIDS"])


def reconcile(input_dir: Path):
    stock: dict[tuple[str, str], int] = {}
    with (input_dir / "opening_stock.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            key = (norm(r["item"]), norm(r["location"]))
            stock[key] = stock.get(key, 0) + qty(r["quantity"])

    events = [*read_a(input_dir / "export_A.csv"), *read_b(input_dir / "export_B.jsonl"),
              *read_c(input_dir / "export_C.txt")]

    # Section 4: keep only the earliest-timestamp copy of each transaction ID.
    kept: dict[str, dict] = {}
    for e in events:
        if e["id"] not in kept or e["order"] < kept[e["id"]]["order"]:
            kept[e["id"]] = e
    ordered = sorted(kept.values(), key=lambda e: e["order"])
    position = {e["id"]: i for i, e in enumerate(ordered)}

    status: dict[str, str] = {}  # id -> "accepted" | "rejected"
    voided: set[str] = set()
    queue: dict[tuple[str, str], list[list]] = {}  # pair -> [[shipment id, unfilled], ...]
    shipped: dict[str, int] = {}  # shipment id -> units shipped so far

    def get(key):
        return stock.get(key, 0)

    def fill(key, ts):
        """Use available stock to fill the pair's backorders, one at a time, in the
        order given by the fill_order policy in effect at this location and time."""
        q = queue.get(key, [])
        j = -1 if policy("fill_order", ts, key[1]) == "newest" else 0
        whole_only = ALL_OR_NOTHING_FILLS and policy("short_shipments", ts, key[1]) == "all_or_nothing"
        while q and get(key) > 0:
            if whole_only and get(key) < q[j][1]:
                break
            take = min(get(key), q[j][1])
            stock[key] -= take
            q[j][1] -= take
            shipped[q[j][0]] += take
            if q[j][1] == 0:
                q.pop(j)

    def apply(deltas, ts, is_void=False) -> bool:
        """Apply (key, delta) pairs atomically; refuse if a result is negative (unless
        a void at a location where negative stock is allowed). Pairs whose stock
        increased then fill their backorders."""
        after, losing = {}, set()
        for key, d in deltas:
            after[key] = after.get(key, get(key)) + d
            if d < 0:
                losing.add(key)
        for key in losing:  # only locations that give up units can cause a rejection
            if after[key] < 0 and not (is_void and policy("void_negative_allowed", ts, key[1])):
                return False
        stock.update(after)
        for key, d in deltas:
            if d > 0:
                fill(key, ts)
        return True

    for i, e in enumerate(ordered):
        t, ok, ts = e["type"], True, e["ts"]
        if t == "receipt":
            ok = apply([((e["item"], e["loc"]), e["qty"])], ts)
        elif t == "shipment":
            key = (e["item"], e["loc"])
            if policy("short_shipments", ts, e["loc"]) == "partial":
                now = max(0, min(get(key), e["qty"]))
            else:
                now = e["qty"] if get(key) >= e["qty"] else 0
            stock[key] = get(key) - now
            shipped[e["id"]] = now
            if e["qty"] > now:
                queue.setdefault(key, []).append([e["id"], e["qty"] - now])
        elif t == "transfer":
            if e["loc"] == e["dest"]:
                ok = SAME_LOCATION_TRANSFER_ACCEPTED  # no effect either way
            else:
                ok = apply([((e["item"], e["loc"]), -e["qty"]),
                            ((e["item"], e["dest"]), e["qty"])], ts)
        elif t == "adjustment":
            key = (e["item"], e["loc"])
            unchanged = get(key) == e["qty"]
            stock[key] = e["qty"]
            if policy("adjustment_fills", ts, e["loc"]) and not (SKIP_UNCHANGED_COUNTS and unchanged):
                fill(key, ts)
        elif t == "void":
            tgt = kept.get(e["target"])
            ok = (
                tgt is not None
                and tgt["type"] in {"receipt", "shipment", "transfer"}
                and position[tgt["id"]] < i
                and status[tgt["id"]] == "accepted"
                and tgt["id"] not in voided
            )
            if ok:
                if tgt["type"] == "receipt":
                    deltas = [((tgt["item"], tgt["loc"]), -tgt["qty"])]
                elif tgt["type"] == "shipment":
                    key = (tgt["item"], tgt["loc"])
                    queue[key] = [b for b in queue.get(key, []) if b[0] != tgt["id"]]
                    deltas = [(key, shipped[tgt["id"]])]
                else:
                    deltas = [((tgt["item"], tgt["dest"]), -tgt["qty"]),
                              ((tgt["item"], tgt["loc"]), tgt["qty"])]
                ok = apply(deltas, ts, is_void=True)
                if ok:
                    voided.add(tgt["id"])
        status[e["id"]] = "accepted" if ok else "rejected"

    final = {k: v for k, v in stock.items() if v > 0}
    rejected = sorted(i for i, s in status.items() if s == "rejected")
    backorders = {sid: (key[0], key[1], left) for key, q in queue.items() for sid, left in q}
    return final, rejected, backorders


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("usage: reconcile.py <input_dir> <output_dir>")
    final, rejected, backorders = reconcile(Path(sys.argv[1]))
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    with (out / "final_stock.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["item", "location", "quantity"])
        for (item, loc), q in sorted(final.items()):
            w.writerow([item, loc, q])
    with (out / "rejected.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["txn_id"])
        for txn in rejected:
            w.writerow([txn])
    with (out / "backorders.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["txn_id", "item", "location", "quantity"])
        for sid, (item, loc, left) in sorted(backorders.items()):
            w.writerow([sid, item, loc, left])


if __name__ == "__main__":
    main()
