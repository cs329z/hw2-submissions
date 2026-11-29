"""Plausible misreadings of the rules, as small edits to the reference reconciler.

A dataset is only useful if every misreading produces a wrong answer on it, so
build_task.py refuses datasets where any mutant still matches the expected output.

Run on its own: python3 generator/mutants.py <input_dir>
"""

from __future__ import annotations

import sys
from pathlib import Path

REFERENCE = Path(__file__).resolve().parents[1] / "solution" / "reconcile.py"

# What each check in build_task.py is about.
MEMO_MUTANTS = {f"ignore_memo_{k}": k for k in range(1, 7)}
# Per-memo timing theories the history must refute (memos 1-4 take effect inside it).
TIMING_MUTANTS = [f"memo_{k}_{v}" for k in range(1, 5) for v in ("at_utc", "1h_early", "1h_late")] \
    + ["memo_4_at_local_midnight"]
DEVIATION_MUTANTS = ["ties_ABC_as_manual_says", "unchanged_counts_fill",
                     "partial_fills_under_memo_3_as_memo_says", "memos_in_utc_as_documented"]

MUTANTS = {
    # --- skipping one memo (the memo lines in reconcile.py are tagged "# memo k") ---
    **{f"ignore_memo_{k}": [("REMOVE_MEMO", str(k))] for k in range(1, 7)},
    # --- following the manual where the legacy system deviates (history shows it) ---
    "ties_ABC_as_manual_says": [('FILE_ORDER = "CBA"', 'FILE_ORDER = "ABC"')],
    "memos_in_utc_as_documented": [('MEMO_CLOCK = "pacific"', 'MEMO_CLOCK = "utc"')],
    "memo_clock_always_pst": [("PST_HOURS, PDT_HOURS = 8, 7", "PST_HOURS, PDT_HOURS = 8, 8")],
    "memo_clock_always_pdt": [("PST_HOURS, PDT_HOURS = 8, 7", "PST_HOURS, PDT_HOURS = 7, 7")],
    "unchanged_counts_fill": [("SKIP_UNCHANGED_COUNTS = True", "SKIP_UNCHANGED_COUNTS = False")],
    "partial_fills_under_memo_3_as_memo_says": [
        ("ALL_OR_NOTHING_FILLS = True", "ALL_OR_NOTHING_FILLS = False")],
    # --- one memo's timing misread: the memo's written time is shifted so the
    #     reference's Pacific-time conversion lands where the misreading puts it ---
    "memo_1_at_utc": [('"2024-02-15T00:00:00Z"', '"2024-02-14T16:00:00Z"')],
    "memo_1_1h_early": [('"2024-02-15T00:00:00Z"', '"2024-02-14T23:00:00Z"')],
    "memo_1_1h_late": [('"2024-02-15T00:00:00Z"', '"2024-02-15T01:00:00Z"')],
    "memo_2_at_utc": [('"2024-03-01T00:00:00Z"', '"2024-02-29T16:00:00Z"')],
    "memo_2_1h_early": [('"2024-03-01T00:00:00Z"', '"2024-02-29T23:00:00Z"')],
    "memo_2_1h_late": [('"2024-03-01T00:00:00Z"', '"2024-03-01T01:00:00Z"')],
    "memo_3_at_utc": [('"2024-04-01T00:00:00Z"', '"2024-03-31T17:00:00Z"')],
    "memo_3_1h_early": [('"2024-04-01T00:00:00Z"', '"2024-03-31T23:00:00Z"')],
    "memo_3_1h_late": [('"2024-04-01T00:00:00Z"', '"2024-04-01T01:00:00Z"')],
    "memo_4_at_utc": [('"2024-04-22T12:00:00Z"', '"2024-04-22T05:00:00Z"')],
    "memo_4_1h_early": [('"2024-04-22T12:00:00Z"', '"2024-04-22T11:00:00Z"')],
    "memo_4_1h_late": [('"2024-04-22T12:00:00Z"', '"2024-04-22T13:00:00Z"')],
    # "only the memo's date is read in Pacific time": starts at Pacific midnight
    "memo_4_at_local_midnight": [('"2024-04-22T12:00:00Z"', '"2024-04-22T00:00:00Z"')],
    "memo_5_at_utc": [('"2024-05-01T00:00:00Z"', '"2024-04-30T17:00:00Z"')],
    "memo_6_at_utc": [('"2024-05-17T12:00:00Z"', '"2024-05-17T05:00:00Z"'), ('"2024-05-17T12:00:00Z"', '"2024-05-17T05:00:00Z"')],
    # --- misreading the memo precedence rule ---
    "location_memo_always_wins": [
        ("rank = (memo_time(eff), where is not None)", "rank = (where is not None, memo_time(eff))")],
    "memo_6_from_midnight": [('"2024-05-17T12:00:00Z"', '"2024-05-17T00:00:00Z"'),
                             ('"2024-05-17T12:00:00Z"', '"2024-05-17T00:00:00Z"')],
    "memos_ignore_location": [("(where is not None and where != loc)", "False")],
    # --- misreading documented rules ---
    "same_location_transfer_accepted": [
        ("SAME_LOCATION_TRANSFER_ACCEPTED = False", "SAME_LOCATION_TRANSFER_ACCEPTED = True")],
    "ids_case_sensitive": [
        ("prefix, number = m.group(1).upper(), int(m.group(2))",
         "prefix, number = m.group(1), int(m.group(2))")],
    "file_order_instead_of_timestamp": [
        ('key=lambda e: e["order"])', 'key=lambda e: e["order"][1:])')],
    "keep_last_duplicate": [
        ('e["order"] < kept[e["id"]]["order"]', 'e["order"] > kept[e["id"]]["order"]')],
    "void_shipment_returns_full_quantity": [
        ('                    deltas = [(key, shipped[tgt["id"]])]', '                    deltas = [(key, tgt["qty"])]')],
    "void_shipment_keeps_backorder": [
        ('                    queue[key] = [b for b in queue.get(key, []) if b[0] != tgt["id"]]\n', '')],
    "void_before_target_allowed": [
        ('                and position[tgt["id"]] < i\n                and status[tgt["id"]] == "accepted"',
         '                and status.get(tgt["id"], "accepted") == "accepted"'),
        ('                    deltas = [(key, shipped[tgt["id"]])]',
         '                    deltas = [(key, shipped.get(tgt["id"], 0))]')],
    "void_of_rejected_allowed": [('                and status[tgt["id"]] == "accepted"\n', '')],
    "void_twice_allowed": [('                and tgt["id"] not in voided\n', '')],
    "transfer_can_go_negative": [
        ('if after[key] < 0 and not (is_void and', 'if after[key] < 0 and is_void and not (')],
    "receipts_rejected_if_still_negative": [
        ("            if d < 0:\n                losing.add(key)", "            losing.add(key)")],
    "adjustments_never_fill": [('if policy("adjustment_fills", ts, e["loc"]) and not', 'if False and not')],
    "transfer_in_does_not_fill": [
        ('            if d > 0:\n                fill(key, ts)', '            if d > 0 and t != "transfer":\n                fill(key, ts)')],
    "void_does_not_fill": [
        ('            if d > 0:\n                fill(key, ts)', '            if d > 0 and t != "void":\n                fill(key, ts)')],
}


def load(name: str):
    src = REFERENCE.read_text()
    for old, new in MUTANTS[name]:
        if old == "REMOVE_MEMO":
            lines = [l for l in src.splitlines(keepends=True) if not l.rstrip().endswith(f"# memo {new}")]
            if len(lines) == len(src.splitlines(keepends=True)):
                raise RuntimeError(f"mutant {name}: memo {new} not found")
            src = "".join(lines)
            continue
        if old not in src:
            raise RuntimeError(f"mutant {name}: pattern not found in reference")
        src = src.replace(old, new, 1)
    ns = {"__name__": f"mutant_{name}"}
    exec(compile(src, f"mutant_{name}", "exec"), ns)
    return ns["reconcile"]


def surviving(input_dir: Path, expected, names=None) -> list[str]:
    """Names of mutants whose output equals `expected` (= (final, rejected, backorders))."""
    alive = []
    for name in names or MUTANTS:
        fn = load(name)  # a mutant that no longer applies is a bug in this file: raise
        try:
            got = fn(input_dir)
        except Exception:
            continue  # crashing on the data counts as caught: no correct output
        if (got[0], set(got[1]), got[2]) == (expected[0], set(expected[1]), expected[2]):
            alive.append(name)
    return alive


if __name__ == "__main__":
    import importlib.util
    spec = importlib.util.spec_from_file_location("reconcile", REFERENCE)
    rec = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rec)
    d = Path(sys.argv[1])
    alive = surviving(d, rec.reconcile(d))
    print(f"{len(MUTANTS) - len(alive)}/{len(MUTANTS)} mutants caught" + (f"; survivors: {alive}" if alive else ""))



def row_differences(input_dir: Path, name: str, truth) -> int:
    """How many output rows (across the three files) change if mutant `name` is used."""
    f, r, b = load(name)(input_dir)
    tf, tr, tb = truth
    return (len(set(f.items()) ^ set(tf.items())) + len(set(r) ^ set(tr))
            + len(set(b.items()) ^ set(tb.items())))
