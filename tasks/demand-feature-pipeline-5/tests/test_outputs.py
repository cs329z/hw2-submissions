"""Verifier.

The verifier first deletes the sample output (`expected.csv`) and any copy
of it from the agent's environment, so the pipeline cannot simply read or
copy the sample answer. Then it runs the agent's pipeline, exactly as
documented in the instruction (`cd /app && python -m pipeline --data <dir>
--out <file>`), on hidden datasets that the agent never saw, generated the
same way as the visible data but covering this year's shifts, in:

  * three two-month datasets (different events from the same period
    as the visible data), and
  * one full-year export, which must also finish within the time limit
    stated in the instruction.

Each dataset's output must match the expected output -- computed
independently by reference.py from the specification's rules -- exactly,
row for row. Only the previous-day feature column is compared (plus
event_id / store_id for row identity). The reward is the fraction of
hidden datasets that match exactly (0 / 0.25 / 0.5 / 0.75 / 1); test.sh
reads that fraction from the summary line printed here. This script exits
0 whenever it ran to completion (even if some datasets fail); only an
unexpected crash exits nonzero.
"""

import csv
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from decimal import Decimal, InvalidOperation
from pathlib import Path

HIDDEN = Path(__file__).resolve().parent / "hidden"
ANSWER_KEY = "expected.csv"  # never given to the pipeline
FULL_YEAR = "full_year"
FULL_YEAR_LIMIT_SECONDS = 60  # the time limit stated in the instruction
OTHER_TIMEOUT_SECONDS = 300
SKIP_DIRS = {"/proc", "/sys", "/dev", "/tests", "/logs"}

HEADER = ["event_id", "store_id", "prev_day_same_hour_total_usd"]
MONEY_RE = re.compile(r"^-?\d+\.\d{2}$")


def remove_expected_csv() -> list[str]:
    """Delete the sample output and every copy of it under /app, so the pipeline
    cannot read or copy the sample answer instead of computing the output."""
    removed = []
    for root, dirs, files in os.walk("/app", topdown=True):
        for name in files:
            if name == ANSWER_KEY:
                path = os.path.join(root, name)
                try:
                    os.remove(path)
                    removed.append(path)
                except OSError:
                    pass
    return removed


def read_enriched(path: Path) -> dict[str, tuple[str, Decimal]]:
    with path.open(newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != HEADER:
            raise ValueError(f"header is {reader.fieldnames}, expected {HEADER}")
        rows = {}
        for row in reader:
            event_id = row["event_id"]
            if event_id in rows:
                raise ValueError(f"duplicate row for {event_id}")
            if not MONEY_RE.fullmatch(row["prev_day_same_hour_total_usd"]):
                raise ValueError(f"prev_day_same_hour_total_usd {row['prev_day_same_hour_total_usd']!r} for {event_id} must have exactly two decimals")
            rows[event_id] = (row["store_id"], Decimal(row["prev_day_same_hour_total_usd"]))
        return rows


def rows_sorted_by_event_id(path: Path) -> bool:
    """True if the output file's rows appear in ascending event_id order."""
    with path.open(newline="") as f:
        ids = [row["event_id"] for row in csv.DictReader(f)]
    return ids == sorted(ids)


def stage_inputs(case: Path, data: Path) -> None:
    """Copy a dataset's input CSVs into `data`, without the answer key."""
    for src in case.iterdir():
        if src.name == ANSWER_KEY:
            continue
        if src.name.endswith(".csv"):
            shutil.copy(src, data / src.name)


def check_dataset(case: Path) -> list[str]:
    """Return a list of problems for one hidden dataset (empty if it matches)."""
    limit = FULL_YEAR_LIMIT_SECONDS if case.name == FULL_YEAR else OTHER_TIMEOUT_SECONDS
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp) / "data"
        data.mkdir()
        stage_inputs(case, data)
        out = Path(tmp) / "enriched.csv"
        start = time.monotonic()
        try:
            run = subprocess.run(
                ["python", "-m", "pipeline", "--data", str(data), "--out", str(out)],
                cwd="/app", capture_output=True, text=True, timeout=limit,
            )
        except subprocess.TimeoutExpired:
            return [f"pipeline did not finish within the {limit} s limit"]
        print(f"    (pipeline ran in {time.monotonic() - start:.1f} s; limit {limit} s)")
        if run.returncode != 0:
            return [f"pipeline exited with code {run.returncode}: {run.stderr.strip()[-800:]}"]
        if not out.exists():
            return ["pipeline did not write the output file"]
        try:
            got = read_enriched(out)
        except (ValueError, KeyError, InvalidOperation) as err:
            return [f"output could not be parsed: {err}"]
        order_ok = rows_sorted_by_event_id(out)

    expected = read_enriched(case / ANSWER_KEY)
    problems = []
    if not order_ok:
        problems.append("output rows are not sorted by event_id")
    for event_id in sorted(expected.keys() | got.keys()):
        if event_id not in got:
            problems.append(f"missing row {event_id} (expected {expected[event_id]})")
        elif event_id not in expected:
            problems.append(f"unexpected row {event_id} = {got[event_id]}")
        elif got[event_id] != expected[event_id]:
            problems.append(f"{event_id}: got {got[event_id]}, expected {expected[event_id]}")
    return problems


def main() -> int:
    remove_expected_csv()
    cases = sorted(p for p in HIDDEN.iterdir() if p.is_dir())
    failed = 0
    for case in cases:
        print(f"hidden dataset '{case.name}':")
        problems = check_dataset(case)
        print(f"[{'PASS' if not problems else f'FAIL ({len(problems)} problem(s))'}] '{case.name}'")
        for problem in problems:
            print(f"    - {problem}")
        failed += bool(problems)
    print(f"\n{len(cases) - failed}/{len(cases)} hidden datasets match")
    return 0


if __name__ == "__main__":
    sys.exit(main())
