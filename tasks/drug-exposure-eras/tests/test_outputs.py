"""Verifier for drug-exposure-eras.

Runs the agent's /app/drug_eras.sql against databases the agent has never
seen and compares the result with the expected eras:

  * edge_cases    hand-built cases with hand-computed answers
  * hidden_seed_* fresh synthetic databases from the same generator as the
                  visible data but with different seeds and patients
  * hidden_large  a fresh database at production scale (40,000 patients).
                  The query must also finish within TIME_FACTOR times the
                  reference query's runtime, measured on the same machine
                  right before, or this database scores 0.

Reward is the mean, over the four databases, of the fraction of
(patient_id, ingredient) groups whose eras are exactly right. A group is
right only if the agent's rows for it match the expected rows exactly, so
extra, missing or wrong rows all count against it.
"""

import sqlite3
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import edge_cases  # noqa: E402
import generate_data  # noqa: E402
from reference import compute_eras  # noqa: E402

AGENT_SQL = Path("/app/drug_eras.sql")
REWARD_FILE = Path("/logs/verifier/reward.txt")
COLUMNS = ["patient_id", "ingredient", "era_start", "era_end", "total_days_supplied", "gap_days"]
HIDDEN_SEEDS = [8675309, 4242]
LARGE_SEED = 271828
LARGE_PATIENTS = 40_000
REFERENCE_SQL = Path(__file__).parent / "reference_query.sql"
TIME_FACTOR = 4.0
MIN_TIME_LIMIT_SEC = 10.0
SMALL_TIME_LIMIT_SEC = 60.0


def write_reward(value: float) -> None:
    REWARD_FILE.parent.mkdir(parents=True, exist_ok=True)
    REWARD_FILE.write_text(f"{value:.4f}\n")
    print(f"REWARD {value:.4f}")


def run_query(db_path: str, sql: str, time_limit: float) -> set[tuple]:
    """Run the query and return its rows. Raises if it errors or exceeds time_limit."""
    con = sqlite3.connect(db_path)
    deadline = time.monotonic() + time_limit
    con.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, 10_000)
    try:
        cur = con.execute(sql)
    except sqlite3.OperationalError as exc:
        if time.monotonic() > deadline:
            raise TimeoutError(f"query did not finish within {time_limit:.1f}s") from exc
        raise
    names = [d[0].lower() for d in cur.description or []]
    if names != COLUMNS:
        raise ValueError(f"expected columns {COLUMNS}, got {names}")
    rows = set()
    try:
        fetched = cur.fetchall()
    except sqlite3.OperationalError as exc:
        if time.monotonic() > deadline:
            raise TimeoutError(f"query did not finish within {time_limit:.1f}s") from exc
        raise
    for r in fetched:
        pid, ingredient, start, end, supply, gap = r
        rows.add((_int(pid), str(ingredient), str(start), str(end), _int(supply), _int(gap)))
    con.close()
    return rows


def _int(value):
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def score(expected: set[tuple], actual: set[tuple]) -> tuple[float, list[str]]:
    exp_groups, act_groups = defaultdict(set), defaultdict(set)
    for row in expected:
        exp_groups[row[:2]].add(row)
    for row in actual:
        act_groups[row[:2]].add(row)
    groups = set(exp_groups) | set(act_groups)
    wrong = sorted(g for g in groups if exp_groups[g] != act_groups[g])
    notes = []
    for g in wrong[:5]:
        notes.append(f"    group {g}")
        notes.append(f"      expected {sorted(exp_groups[g])}")
        notes.append(f"      got      {sorted(act_groups[g])}")
    return (len(groups) - len(wrong)) / len(groups), notes


def prepare_datasets(tmp: str) -> list[tuple]:
    """Build the hidden databases and expected answers: (name, path, expected, time_limit)."""
    datasets = []
    edge_db = f"{tmp}/edge_cases.db"
    edge_cases.build(edge_db)
    datasets.append(("edge_cases", edge_db, edge_cases.EXPECTED, SMALL_TIME_LIMIT_SEC))
    for seed in HIDDEN_SEEDS:
        path = f"{tmp}/hidden_{seed}.db"
        generate_data.build(path, seed, 300)
        datasets.append((f"hidden_seed_{seed}", path, compute_eras(path), SMALL_TIME_LIMIT_SEC))

    # Production-scale database. Time the reference query on this machine to
    # set the time limit, so a slower machine gets a proportionally longer limit.
    large = f"{tmp}/hidden_large.db"
    generate_data.build(large, LARGE_SEED, LARGE_PATIENTS)
    expected_large = compute_eras(large)
    start = time.monotonic()
    run_query(large, REFERENCE_SQL.read_text(), 3600)
    reference_sec = time.monotonic() - start
    limit = max(TIME_FACTOR * reference_sec, MIN_TIME_LIMIT_SEC)
    print(f"hidden_large: reference query took {reference_sec:.1f}s; time limit {limit:.1f}s")
    datasets.append(("hidden_large", large, expected_large, limit))
    return datasets


def evaluate(sql: str, datasets: list[tuple]) -> float:
    """Score the query on every dataset, print details, and return the reward."""
    scores = []
    for name, path, expected, time_limit in datasets:
        try:
            start = time.monotonic()
            actual = run_query(path, sql, time_limit)
            elapsed = time.monotonic() - start
            frac, notes = score(expected, actual)
        except Exception as exc:  # SQL error, wrong columns, timeout
            elapsed = time.monotonic() - start
            frac, notes = 0.0, [f"    error: {type(exc).__name__}: {exc}"]
        scores.append(frac)
        print(f"{name}: {frac:.4f} of patient-ingredient groups correct ({elapsed:.1f}s)")
        for line in notes:
            print(line)
    return sum(scores) / len(scores)


def main() -> None:
    if not AGENT_SQL.is_file() or not AGENT_SQL.read_text().strip():
        print(f"FAIL: {AGENT_SQL} is missing or empty")
        write_reward(0.0)
        return
    sql = AGENT_SQL.read_text()
    with tempfile.TemporaryDirectory() as tmp:
        write_reward(evaluate(sql, prepare_datasets(tmp)))


if __name__ == "__main__":
    main()
