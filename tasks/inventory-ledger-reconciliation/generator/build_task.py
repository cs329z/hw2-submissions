"""Freeze the datasets into the task.

Run: python3 generator/build_task.py --seed 13   (from the task directory)

Writes:
  environment/data/                    May 2024: the month the agent reconciles
  environment/history/2024-0M/data/    February-April inputs (M = 2, 3, 4)
  environment/history/2024-0M/output/  the legacy system's output for those months
  tests/expected/                      the hidden correct output for May
  generator/build_report.json          which month refutes which alternative policy

Refuses to build unless, for every dataset, the generator's intended outcomes
match the reference reconciler, and:
  * every mutant in generator/mutants.py gives a wrong answer for May, except
    ignoring memo 1 (it was withdrawn by memo 4 before May), so every memo still in
    force and every legacy deviation changes May's answer;
  * both legacy deviations and memo 1 change at least one history month's output,
    so the deviations can be discovered from the history.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("reconcile", TASK / "solution" / "reconcile.py")
rec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rec)
sys.path.insert(0, str(Path(__file__).parent))
import mutants  # noqa: E402

HISTORY_MONTHS = (2, 3, 4)
# ignore_memo_1: withdrawn by memo 4 on Apr 22, so irrelevant to May.
# memo_clock_always_pdt: only changes memos dated before the Mar 10 DST switch.
# Per-memo timing of memos 1-4 only matters inside the history months.
MAY_EXEMPT = {"ignore_memo_1", "memo_clock_always_pdt", *mutants.TIMING_MUTANTS}
# What the history must refute: every deviation, the memos it covers (1-4, so that
# ignoring one is never consistent with the evidence), and a fixed UTC offset.
MUST_SHOW_IN_HISTORY = set(mutants.DEVIATION_MUTANTS) | set(mutants.TIMING_MUTANTS) | {
    "ignore_memo_1", "ignore_memo_2", "ignore_memo_4", "memo_clock_always_pst",
    "void_does_not_fill"}
NICE_IN_HISTORY = {"ignore_memo_3", "memo_clock_always_pdt"}


def generate(seed: int, month: int, tmp: Path):
    out = tmp / f"2024-{month:02d}-{seed}"
    subprocess.run([sys.executable, "-B", str(TASK / "generator" / "generate.py"), "--seed",
                    str(seed), "--month", str(month), "--out", str(out)],
                   check=True, capture_output=True)
    intended = json.loads((out / "intended.json").read_text())
    result = rec.reconcile(out / "data")
    final, rejected, backorders = result
    want_rej = {i for i, s in intended["status"].items() if s == "rejected"}
    want_stock = {tuple(k.split(",")): v for k, v in intended["final_stock"].items()}
    want_bo = {k: tuple(v) for k, v in intended["backorders"].items()}
    if set(rejected) != want_rej or final != want_stock or backorders != want_bo:
        raise SystemExit(f"2024-{month:02d} seed {seed}: generator and reconciler disagree")
    return out, result


def caught(data_dir: Path, result, names) -> set[str]:
    """Which of these mutants give a different output from the truth on this dataset."""
    return set(names) - set(mutants.surviving(data_dir, result, list(names)))


def replace(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


def write_output(data_dir: Path, dst: Path) -> None:
    subprocess.run([sys.executable, "-B", str(TASK / "solution" / "reconcile.py"),
                    str(data_dir), str(dst)], check=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True, help="seed for May")
    ap.add_argument("--history-seed-start", type=int, default=100)
    ap.add_argument("--history-seeds", help="pin seeds per month (or auto), e.g. auto,auto,200")
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        may, may_result = generate(a.seed, 5, tmp)
        alive = set(mutants.surviving(may / "data", may_result)) - MAY_EXEMPT
        if alive:
            raise SystemExit(f"May seed {a.seed}: these would still pass, pick another seed: "
                             f"{sorted(alive)}")

        # One dataset per history month; together they must reveal both deviations
        # and memo 1. Prefer months that also show memos 2-4 in action.
        watch = MUST_SHOW_IN_HISTORY | NICE_IN_HISTORY
        chosen, covered = {}, set()
        for month in HISTORY_MONTHS:
            best = None
            pin = a.history_seeds and a.history_seeds.split(",")[HISTORY_MONTHS.index(month)]
            pinned = int(pin) if pin and pin != "auto" else None
            for seed in ([pinned] if pinned else range(a.history_seed_start, a.history_seed_start + 40)):
                out, res = generate(seed, month, tmp)
                got = caught(out / "data", res, watch)
                score = (len((got - covered) & MUST_SHOW_IN_HISTORY), len(got - covered), len(got))
                if best is None or score > best[0]:
                    best = (score, seed, out, got)
            _, seed, out, got = best
            chosen[month] = (seed, out, got)
            covered |= got
        missing = MUST_SHOW_IN_HISTORY - covered
        if missing:
            raise SystemExit(f"history does not reveal: {sorted(missing)}; "
                             "try another --history-seed-start")

        replace(may / "data", TASK / "environment" / "data")
        write_output(may / "data", TASK / "tests" / "expected")
        hist = TASK / "environment" / "history"
        if hist.exists():
            shutil.rmtree(hist)
        for month, (seed, out, _) in chosen.items():
            replace(out / "data", hist / f"2024-{month:02d}" / "data")
            write_output(out / "data", hist / f"2024-{month:02d}" / "output")
        sample = TASK / "environment" / "sample"
        if sample.exists():
            shutil.rmtree(sample)
        shutil.copy(may / "intended.json", TASK / "generator" / "intended_frozen.json")

    # No wrong theory may fit the history unless it also misreads a May-only memo or
    # rule (those can only be learned from the text). See generator/ambiguity.py.
    amb = subprocess.run([sys.executable, "-B", str(TASK / "generator" / "ambiguity.py"),
                          str(TASK)], capture_output=True, text=True, check=True).stdout.strip()
    if not amb.startswith("0 "):
        raise SystemExit(f"history is ambiguous: {amb}")

    report = {
        "may_seed": a.seed,
        "history_seeds": {f"2024-{m:02d}": sd for m, (sd, _, _) in chosen.items()},
        "visible_in_history_month": {n: [f"2024-{m:02d}" for m, (_, _, got) in chosen.items()
                                         if n in got] for n in sorted(watch)},
        "rows_changed_in_history_by_deviation": {
            n: {f"2024-{m:02d}": mutants.row_differences(hist / f"2024-{m:02d}" / "data", n,
                                                         rec.reconcile(hist / f"2024-{m:02d}" / "data"))
                for m in chosen} for n in mutants.DEVIATION_MUTANTS},
        "rows_changed_in_may_by_deviation": {
            n: mutants.row_differences(TASK / "environment" / "data", n, may_result)
            for n in mutants.DEVIATION_MUTANTS},
        "ambiguous_wrong_theories_fitting_history": amb,
        "mutants_caught_on_may": f"{len(mutants.MUTANTS) - len(MAY_EXEMPT)}/"
                                 f"{len(mutants.MUTANTS) - len(MAY_EXEMPT)} "
                                 f"(ignore_memo_1 exempt: withdrawn before May)",
    }
    (TASK / "generator" / "build_report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
