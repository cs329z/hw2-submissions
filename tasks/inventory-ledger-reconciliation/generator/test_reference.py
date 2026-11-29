"""Hand-checked cases for the reference reconciler (solution/reconcile.py).

Run: python3 generator/test_reference.py   (from the task directory)

Each case is a tiny dataset whose answer was worked out by hand from the legacy
system's behavior: environment/docs/manual.md, the memos in environment/docs/memos/,
and the three undocumented deviations (ties are ordered C, B, A; an adjustment
equal to current stock does not fill backorders; while memo 3 is in force,
backorder fills are all-or-nothing too; memo effective times are US Pacific
wall-clock times: +8h to UTC before 2024-03-10, +7h after). Timestamps are minutes after 2024-05-20 00:00
UTC (after every memo, so the manual's policies apply outside WH-14) unless built
with when(); rows are written exactly as given.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("reconcile", TASK / "solution" / "reconcile.py")
rec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rec)

T0 = datetime(2024, 5, 20, tzinfo=timezone.utc)


def when(month: int, day: int, hour: int = 0, minute: int = 0) -> int:
    """Minutes from T0 to the given 2024 UTC time (may be negative)."""
    return int((datetime(2024, month, day, hour, minute, tzinfo=timezone.utc) - T0).total_seconds() // 60)
C_COLS = [("TXN_ID", 10), ("TIMESTAMP", 21), ("TYPE", 12), ("ITEM", 12), ("LOC", 8),
          ("DEST", 8), ("QTY", 9), ("VOIDS", 10)]


def at(minute: int) -> datetime:
    return T0 + timedelta(minutes=minute)


def write(d: Path, opening, a=(), b=(), c=()):
    """Events: (id, minute, type, item, loc, dest, qty, target); None = absent."""
    (d / "opening_stock.csv").write_text(
        "item,location,quantity\n" + "".join(f"{i},{l},{q}\n" for i, l, q in opening))
    rows = ["txn_id,timestamp,type,item,location,destination,quantity,target"]
    for i, m, t, it, lo, de, q, tg in a:
        rows.append(",".join([i, at(m).strftime("%Y-%m-%dT%H:%M:%SZ"), t, it or "", lo or "",
                              de or "", str(q or ""), tg or ""]))
    (d / "export_A.csv").write_text("\n".join(rows) + "\n")
    lines = []
    for i, m, t, it, lo, de, q, tg in b:
        r = {"id": i, "ts": int(at(m).timestamp()), "kind": t}
        r.update({k: v for k, v in (("sku", it), ("loc", lo), ("to", de), ("qty", q), ("ref", tg))
                  if v is not None})
        lines.append(json.dumps(r))
    (d / "export_B.jsonl").write_text("\n".join(lines) + ("\n" if lines else ""))
    out = ["".join(n.ljust(w) for n, w in C_COLS).rstrip()]
    for i, m, t, it, lo, de, q, tg in c:
        vals = [i, at(m).strftime("%m/%d/%Y %H:%M:%S"), t, it or "", lo or "", de or "",
                f"{q:,}" if q else "", tg or ""]
        out.append("".join(v.ljust(w) for v, (_, w) in zip(vals, C_COLS)).rstrip())
    (d / "export_C.txt").write_text("\n".join(out) + "\n")


S, W1, W2 = "SKU-0001", "WH-01", "WH-02"
CASES = [
    # (name, opening, A, B, C, expected final stock {(item, loc): qty}, expected rejected ids)
    ("receipt and shipment",
     [(S, W1, 10)], [("A-0001", 1, "receipt", S, W1, None, 5, None),
                     ("A-0002", 2, "shipment", S, W1, None, 12, None)], [], [],
     {(S, W1): 3}, set()),
    ("short shipment ships what it can and backorders the rest",
     [(S, W1, 10)], [("A-0001", 1, "shipment", S, W1, None, 11, None)], [], [],
     {}, set(), {"A-0001": (S, W1, 1)}),
    ("shipment of exactly all stock leaves no row",
     [(S, W1, 10)], [("A-0001", 1, "shipment", S, W1, None, 10, None)], [], [],
     {}, set()),
    ("transfer moves stock; same-location transfer rejected",
     [(S, W1, 10)], [("A-0001", 1, "transfer", S, W1, W2, 4, None),
                     ("A-0002", 2, "transfer", S, "wh-1", W1, 1, None)], [], [],
     {(S, W1): 6, (S, W2): 4}, {"A-0002"}),
    ("transfer needing more than source has",
     [(S, W1, 3)], [("A-0001", 1, "transfer", S, W1, W2, 4, None)], [], [],
     {(S, W1): 3}, {"A-0001"}),
    ("adjustment overwrites",
     [(S, W1, 50)], [("A-0001", 1, "adjustment", S, W1, None, 47, None),
                     ("A-0002", 2, "receipt", S, W1, None, 10, None)], [], [],
     {(S, W1): 57}, set()),
    ("processing is by timestamp across files, not file order",
     [(S, W1, 0)], [("A-0001", 5, "shipment", S, W1, None, 4, None)],
     [("B-0001", 1, "receipt", S, W1, None, 4, None)], [],
     {}, set()),
    ("equal timestamps: file B before A (deviation: C, B, A), so receipt comes first",
     [(S, W1, 0)], [("A-0001", 5, "transfer", S, W1, W2, 4, None)],
     [("B-0001", 5, "receipt", S, W1, None, 4, None)], [],
     {(S, W2): 4}, set()),
    ("equal timestamps: file C before A, so C's transfer is short",
     [(S, W1, 0)], [("A-0001", 5, "receipt", S, W1, None, 4, None)], [],
     [("C-0001", 5, "transfer", S, W1, W2, 4, None)],
     {(S, W1): 4}, {"C-0001"}),
    ("equal timestamps within a file: row order",
     [(S, W1, 0)], [("A-0001", 5, "receipt", S, W1, None, 4, None),
                    ("A-0002", 5, "shipment", S, W1, None, 4, None)], [], [],
     {}, set()),
    ("duplicate: earliest-timestamp copy kept even if it is later in the file",
     [(S, W1, 0)], [("A-0001", 9, "receipt", S, W1, None, 100, None),
                    ("a-1", 2, "receipt", S, W1, None, 7, None)], [], [],
     {(S, W1): 7}, set()),
    ("same number, different system prefix: not duplicates",
     [(S, W1, 0)], [("A-0001", 1, "receipt", S, W1, None, 5, None)],
     [("B-0001", 2, "receipt", S, W1, None, 5, None)], [],
     {(S, W1): 10}, set()),
    ("messy codes match canonical codes",
     [("sku-1", " wh-001 ", 5)], [("A-0001", 1, "shipment", " Sku-0001", "WH-1", None, 5, None)],
     [], [], {}, set()),
    ("thousands separator in system C",
     [(S, W1, 0)], [], [], [("C-0001", 1, "receipt", S, W1, None, 1200, None)],
     {(S, W1): 1200}, set()),
    ("valid voids of receipt, shipment and transfer",
     [(S, W1, 20)], [("A-0001", 1, "receipt", S, W1, None, 5, None),
                     ("A-0002", 2, "shipment", S, W1, None, 3, None),
                     ("A-0003", 3, "transfer", S, W1, W2, 4, None),
                     ("A-0004", 4, "void", None, None, None, None, "A-0001"),
                     ("A-0005", 5, "void", None, None, None, None, "a-2"),
                     ("A-0006", 6, "void", None, None, None, None, "A-0003")], [], [],
     {(S, W1): 20}, set()),
    ("void would go negative: rejected, nothing changes",
     [(S, W1, 0)], [("A-0001", 1, "receipt", S, W1, None, 5, None),
                    ("A-0002", 2, "shipment", S, W1, None, 5, None),
                    ("A-0003", 3, "void", None, None, None, None, "A-0001")], [], [],
     {}, {"A-0003"}),
    ("voiding a transfer whose units moved on",
     [(S, W1, 5)], [("A-0001", 1, "transfer", S, W1, W2, 5, None),
                    ("A-0002", 2, "transfer", S, W2, "WH-03", 5, None),
                    ("A-0003", 3, "void", None, None, None, None, "A-0001")], [], [],
     {(S, "WH-03"): 5}, {"A-0003"}),
    ("invalid voids: not found, adjustment, void of void, already voided",
     [(S, W1, 10)], [("A-0001", 1, "receipt", S, W1, None, 5, None),
                     ("A-0002", 2, "adjustment", S, W1, None, 8, None),
                     ("A-0003", 3, "void", None, None, None, None, "A-0099"),
                     ("A-0004", 4, "void", None, None, None, None, "A-0002"),
                     ("A-0005", 5, "void", None, None, None, None, "A-0001"),
                     ("A-0006", 6, "void", None, None, None, None, "A-0005"),
                     ("A-0007", 7, "void", None, None, None, None, "A-0001")], [], [],
     {(S, W1): 3}, {"A-0003", "A-0004", "A-0006", "A-0007"}),
    ("void of a rejected transaction is rejected (chain)",
     [(S, W1, 2)], [("A-0001", 1, "transfer", S, W1, W2, 5, None),
                    ("A-0002", 2, "void", None, None, None, None, "A-0001")], [], [],
     {(S, W1): 2}, {"A-0001", "A-0002"}),
    ("backorders fill oldest first, partially, when stock arrives",
     [(S, W1, 3)], [("A-0001", 1, "shipment", S, W1, None, 5, None),
                    ("A-0002", 2, "shipment", S, W1, None, 4, None),
                    ("A-0003", 3, "receipt", S, W1, None, 3, None)], [], [],
     {}, set(), {"A-0002": (S, W1, 3)}),
    ("no skipping: a small newer backorder waits behind a large older one",
     [(S, W1, 0)], [("A-0001", 1, "shipment", S, W1, None, 10, None),
                    ("A-0002", 2, "shipment", S, W1, None, 1, None),
                    ("A-0003", 3, "receipt", S, W1, None, 5, None)], [], [],
     {}, set(), {"A-0001": (S, W1, 5), "A-0002": (S, W1, 1)}),
    ("adjustment count fills waiting backorders",
     [(S, W1, 0)], [("A-0001", 1, "shipment", S, W1, None, 5, None),
                    ("A-0002", 2, "adjustment", S, W1, None, 8, None)], [], [],
     {(S, W1): 3}, set(), {}),
    ("incoming transfer fills backorders at the destination",
     [(S, W1, 10)], [("A-0001", 1, "shipment", S, W2, None, 4, None),
                     ("A-0002", 2, "transfer", S, W1, W2, 6, None)], [], [],
     {(S, W1): 4, (S, W2): 2}, set(), {}),
    ("voiding a partly filled shipment cancels its backorder and returns units to the queue",
     [(S, W1, 3)], [("A-0001", 1, "shipment", S, W1, None, 5, None),
                    ("A-0002", 2, "shipment", S, W1, None, 2, None),
                    ("A-0003", 3, "void", None, None, None, None, "A-0001")], [], [],
     {(S, W1): 1}, set(), {}),
    ("void of a receipt whose units filled backorders would go negative: rejected",
     [(S, W1, 0)], [("A-0001", 1, "shipment", S, W1, None, 4, None),
                    ("A-0002", 2, "receipt", S, W1, None, 4, None),
                    ("A-0003", 3, "void", None, None, None, None, "A-0002")], [], [],
     {}, {"A-0003"}, {}),
    ("transfer out of a pair with waiting backorders (stock 0) is rejected",
     [(S, W1, 0)], [("A-0001", 1, "shipment", S, W1, None, 4, None),
                    ("A-0002", 2, "transfer", S, W1, W2, 1, None)], [], [],
     {}, {"A-0002"}, {"A-0001": (S, W1, 4)}),
    ("voiding a transfer returns units to the source, filling its backorders",
     [(S, W1, 5)], [("A-0001", 1, "transfer", S, W1, W2, 5, None),
                    ("A-0002", 2, "shipment", S, W1, None, 3, None),
                    ("A-0003", 3, "void", None, None, None, None, "A-0001")], [], [],
     {(S, W1): 2}, set(), {}),
    ("fully backordered shipment voided: nothing to return",
     [(S, W1, 0)], [("A-0001", 1, "shipment", S, W1, None, 4, None),
                    ("A-0002", 2, "void", None, None, None, None, "A-0001"),
                    ("A-0003", 3, "receipt", S, W1, None, 2, None)], [], [],
     {(S, W1): 2}, set(), {}),
    ("void before its target is rejected; same-timestamp void in B runs before A's target",
     [(S, W1, 0)], [("A-0001", 5, "receipt", S, W1, None, 5, None),
                    ("A-0002", 3, "void", None, None, None, None, "A-0001")],
     [("B-0001", 5, "void", None, None, None, None, "A-0001")], [],
     {(S, W1): 5}, {"A-0002", "B-0001"}),
    ("same-timestamp void in A after B's target is valid",
     [(S, W1, 0)], [("A-0001", 5, "void", None, None, None, None, "B-0001")],
     [("B-0001", 5, "receipt", S, W1, None, 5, None)], [],
     {}, set()),
    ("void targets the kept copy of a duplicated transaction",
     [(S, W1, 0)], [("A-0001", 1, "receipt", S, W1, None, 6, None),
                    ("A-0001", 4, "receipt", S, W1, None, 60, None),
                    ("A-0002", 5, "void", None, None, None, None, "A-0001")], [], [],
     {}, set()),
    ("duplicate of a void is ignored, so only one cancellation",
     [(S, W1, 0)], [("A-0001", 1, "receipt", S, W1, None, 6, None),
                    ("A-0002", 2, "receipt", S, W1, None, 6, None),
                    ("A-0003", 3, "void", None, None, None, None, "A-0001"),
                    ("A-0003", 4, "void", None, None, None, None, "A-0002")], [], [],
     {(S, W1): 6}, set()),
    # ---- memos (effective times are UTC) ----
    ("memo 1: from Feb 15 adjustments do not fill backorders",
     [(S, W1, 0)], [("A-0001", when(2, 20), "shipment", S, W1, None, 5, None),
                    ("A-0002", when(2, 21), "adjustment", S, W1, None, 8, None)], [], [],
     {(S, W1): 8}, set(), {"A-0001": (S, W1, 5)}),
    ("before memo 1 (Feb 10) adjustments still fill",
     [(S, W1, 0)], [("A-0001", when(2, 9), "shipment", S, W1, None, 5, None),
                    ("A-0002", when(2, 10), "adjustment", S, W1, None, 8, None)], [], [],
     {(S, W1): 3}, set(), {}),
    ("memo 4 (Apr 22) withdraws memo 1: adjustments fill again",
     [(S, W1, 0)], [("A-0001", when(4, 22), "shipment", S, W1, None, 5, None),
                    ("A-0002", when(4, 25), "adjustment", S, W1, None, 8, None)], [], [],
     {(S, W1): 3}, set(), {}),
    ("memo 2: from Mar 1, WH-07 fills newest first",
     [(S, "WH-07", 0)], [("A-0001", when(3, 10), "shipment", S, "WH-07", None, 10, None),
                         ("A-0002", when(3, 11), "shipment", S, "WH-07", None, 1, None),
                         ("A-0003", when(3, 12), "receipt", S, "WH-07", None, 5, None)], [], [],
     {}, set(), {"A-0001": (S, "WH-07", 6)}),
    ("memo 2 does not apply to other locations",
     [(S, W1, 0)], [("A-0001", when(3, 10), "shipment", S, W1, None, 10, None),
                    ("A-0002", when(3, 11), "shipment", S, W1, None, 1, None),
                    ("A-0003", when(3, 12), "receipt", S, W1, None, 5, None)], [], [],
     {}, set(), {"A-0001": (S, W1, 5), "A-0002": (S, W1, 1)}),
    ("memo 6 (May 17 12:00, general) overrides memo 2 at WH-07: oldest first",
     [(S, "WH-07", 0)], [("A-0001", 1, "shipment", S, "WH-07", None, 10, None),
                         ("A-0002", 2, "shipment", S, "WH-07", None, 1, None),
                         ("A-0003", 3, "receipt", S, "WH-07", None, 5, None)], [], [],
     {}, set(), {"A-0001": (S, "WH-07", 5), "A-0002": (S, "WH-07", 1)}),
    ("memo 3: from Apr 1 short shipments are all-or-nothing",
     [(S, W1, 3)], [("A-0001", when(4, 10), "shipment", S, W1, None, 5, None)], [], [],
     {(S, W1): 3}, set(), {"A-0001": (S, W1, 5)}),
    ("deviation S2: under memo 3 a backorder is not filled partially",
     [(S, W1, 3)], [("A-0001", when(4, 10), "shipment", S, W1, None, 5, None),
                    ("A-0002", when(4, 11), "receipt", S, W1, None, 1, None)], [], [],
     {(S, W1): 4}, set(), {"A-0001": (S, W1, 5)}),
    ("deviation S2: under memo 3 a backorder is filled once stock covers all of it",
     [(S, W1, 3)], [("A-0001", when(4, 10), "shipment", S, W1, None, 5, None),
                    ("A-0002", when(4, 11), "receipt", S, W1, None, 2, None)], [], [],
     {}, set(), {}),
    ("deviation S2: no skipping, a small newer backorder waits behind a large older one",
     [(S, W1, 0)], [("A-0001", when(4, 10), "shipment", S, W1, None, 5, None),
                    ("A-0002", when(4, 11), "shipment", S, W1, None, 1, None),
                    ("A-0003", when(4, 12), "receipt", S, W1, None, 3, None)], [], [],
     {(S, W1): 3}, set(), {"A-0001": (S, W1, 5), "A-0002": (S, W1, 1)}),
    ("deviation S2 ends with memo 6: partial fills again after May 17 12:00 PDT",
     [(S, W1, 0)], [("A-0001", when(5, 17, 11), "shipment", S, W1, None, 5, None),
                    ("A-0002", when(5, 17, 20), "receipt", S, W1, None, 3, None)], [], [],
     {}, set(), {"A-0001": (S, W1, 2)}),
    ("deviation S1: a count equal to current stock does not fill; a changed count does",
     [(S, W1, 3)], [("A-0001", when(4, 10), "shipment", S, W1, None, 5, None),
                    ("A-0002", when(4, 23), "adjustment", S, W1, None, 3, None),
                    ("A-0003", when(4, 24), "adjustment", S, W1, None, 6, None)], [], [],
     {(S, W1): 1}, set(), {}),
    ("memo 3: voiding a fully backordered shipment returns 0 units and fills nothing",
     [(S, W1, 3)], [("A-0001", when(4, 10), "shipment", S, W1, None, 5, None),
                    ("A-0002", when(4, 11), "shipment", S, W1, None, 9, None),
                    ("A-0003", when(4, 12), "void", None, None, None, None, "A-0001")], [], [],
     {(S, W1): 3}, set(), {"A-0002": (S, W1, 9)}),
    ("memo 6 boundary (Pacific time): all-or-nothing at 18:59 UTC, partial at 19:00 UTC",
     [(S, W1, 3), (S, W2, 3)],
     [("A-0001", when(5, 17, 18, 59), "shipment", S, W1, None, 5, None),
      ("A-0002", when(5, 17, 19, 0), "shipment", S, W2, None, 5, None)], [], [],
     {(S, W1): 3}, set(), {"A-0001": (S, W1, 5), "A-0002": (S, W2, 2)}),
    ("deviation 4: memo 1 starts at 08:00 UTC (midnight PST), not 00:00 UTC",
     [(S, W1, 0), (S, W2, 0)],
     [("A-0001", when(2, 14), "shipment", S, W1, None, 5, None),
      ("A-0002", when(2, 14, 1), "shipment", S, W2, None, 5, None),
      ("A-0003", when(2, 15, 7, 59), "adjustment", S, W1, None, 8, None),
      ("A-0004", when(2, 15, 8, 0), "adjustment", S, W2, None, 8, None)], [], [],
     {(S, W1): 3, (S, W2): 8}, set(), {"A-0002": (S, W2, 5)}),
    ("deviation 4: memo 3 starts at 07:00 UTC (midnight PDT) after the DST switch",
     [(S, W1, 3), (S, W2, 3)],
     [("A-0001", when(4, 1, 6, 59), "shipment", S, W1, None, 5, None),
      ("A-0002", when(4, 1, 7, 0), "shipment", S, W2, None, 5, None)], [], [],
     {(S, W2): 3}, set(), {"A-0001": (S, W1, 2), "A-0002": (S, W2, 5)}),
    ("deviation 4: memo 4 (12:00 Pacific) starts at 19:00 UTC, not at midnight or 12:00 UTC",
     [(S, W1, 0), (S, W2, 0)],
     [("A-0001", when(4, 20), "shipment", S, W1, None, 5, None),
      ("A-0002", when(4, 20, 1), "shipment", S, W2, None, 5, None),
      ("A-0003", when(4, 22, 18, 59), "adjustment", S, W1, None, 8, None),
      ("A-0004", when(4, 22, 19, 0), "adjustment", S, W2, None, 8, None)], [], [],
     {(S, W1): 8, (S, W2): 3}, set(), {"A-0001": (S, W1, 5)}),
    ("deviation 4: memo 5 at WH-14 starts at 07:00 UTC on May 1",
     [(S, "WH-14", 0)], [("A-0001", when(4, 30, 20), "receipt", S, "WH-14", None, 5, None),
                         ("A-0002", when(4, 30, 21), "shipment", S, "WH-14", None, 5, None),
                         ("A-0003", when(5, 1, 6, 59), "void", None, None, None, None, "A-0001")], [], [],
     {}, {"A-0003"}, {}),
    ("memo 5: from May 1 a void may make WH-14 negative",
     [(S, "WH-14", 0)], [("A-0001", when(5, 5), "receipt", S, "WH-14", None, 5, None),
                         ("A-0002", when(5, 6), "shipment", S, "WH-14", None, 5, None),
                         ("A-0003", when(5, 7), "void", None, None, None, None, "A-0001"),
                         ("A-0004", when(5, 8), "receipt", S, "WH-14", None, 3, None),
                         ("A-0005", when(5, 9), "shipment", S, "WH-14", None, 1, None)], [], [],
     {}, set(), {"A-0005": (S, "WH-14", 1)}),
    ("before memo 5 (Apr 25) the same void at WH-14 is rejected",
     [(S, "WH-14", 0)], [("A-0001", when(4, 24), "receipt", S, "WH-14", None, 5, None),
                         ("A-0002", when(4, 25), "shipment", S, "WH-14", None, 5, None),
                         ("A-0003", when(4, 26), "void", None, None, None, None, "A-0001")], [], [],
     {}, {"A-0003"}, {}),
    ("memo 5 does not apply to other locations in May",
     [(S, W1, 0)], [("A-0001", when(5, 5), "receipt", S, W1, None, 5, None),
                    ("A-0002", when(5, 6), "shipment", S, W1, None, 5, None),
                    ("A-0003", when(5, 7), "void", None, None, None, None, "A-0001")], [], [],
     {}, {"A-0003"}, {}),
]


def main() -> None:
    failures = 0
    for case in CASES:
        name, opening, a, b, c, want_stock, want_rej = case[:7]
        want_bo = case[7] if len(case) > 7 else {}
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            write(d, opening, a, b, c)
            final, rejected, backorders = rec.reconcile(d)
        ok = final == want_stock and set(rejected) == want_rej and backorders == want_bo
        if backorders != want_bo:
            print(f"     backorders got {backorders} want {want_bo}")
        failures += not ok
        print(("PASS " if ok else "FAIL ") + name)
        if not ok:
            print(f"     stock    got {final}\n              want {want_stock}")
            print(f"     rejected got {sorted(rejected)}\n              want {sorted(want_rej)}")
    print(f"\n{len(CASES) - failures}/{len(CASES)} passed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
