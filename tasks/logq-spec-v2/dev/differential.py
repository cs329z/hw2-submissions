"""Check an implementation of logq against dashq on random queries and records.

    docker run --rm -v "$PWD":/task logq-task:dev \
        python /task/dev/differential.py /task/solution [N_QUERIES] [SEED]

The first argument is a directory containing a `logq` package.
"""

from __future__ import annotations

import json
import random
import sys

sys.path.insert(0, "/task/dev")
from fuzz import dashq_matches, distinct_records, rand_bad_query, rand_query  # noqa: E402

impl, n_queries = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2000
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1
sys.path.insert(0, impl)
import logq  # noqa: E402
assert logq.__file__.startswith(impl), f"imported {logq.__file__}, not {impl}"

rng = random.Random(seed)
records = distinct_records(rng, 60)
mismatches = 0
checked = 0
for k in range(n_queries):
    query = rand_bad_query(rng) if k % 4 == 3 else rand_query(rng)
    expected = dashq_matches(query, records)
    try:
        compiled = logq.compile(query)
        got = [compiled.matches(r) for r in records]
    except logq.QueryError as error:
        got = ("error", getattr(error, "column", None))
    except Exception as error:  # noqa: BLE001 - a crash is a mismatch
        got = ("crash", type(error).__name__)
    checked += 1
    if expected != got:
        mismatches += 1
        if mismatches <= 15:
            if isinstance(expected, tuple) or isinstance(got, tuple):
                print(f"MISMATCH {query!r}: dashq={expected} logq={got}")
            else:
                bad = [r for r, e, g in zip(records, expected, got) if e != g][:2]
                print(f"MISMATCH {query!r}: e.g. {json.dumps(bad, ensure_ascii=False)} dashq={[e for e, g in zip(expected, got) if e != g][:2]}")
print(f"{checked} queries x {len(records)} records, {mismatches} mismatching queries")
