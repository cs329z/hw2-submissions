"""Compare an implementation's command line with dashq, byte for byte.

    docker run --rm -v "$PWD":/task logq-task:dev \
        python /task/dev/differential_cli.py /task/solution [N_RUNS] [SEED]

Each run writes a random log file and runs both tools with random options
(--count, --fields, --sort) and a random query, comparing exit status and
stdout exactly.
"""

from __future__ import annotations

import json
import os
import random
import subprocess
import sys
import tempfile

sys.path.insert(0, "/task/dev")
from fuzz import line_for, rand_options, rand_query  # noqa: E402

impl = sys.argv[1]
runs = int(sys.argv[2]) if len(sys.argv) > 2 else 300
rng = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 7)


def run(cmd, path):
    env = dict(os.environ, PYTHONPATH=impl)
    proc = subprocess.run(cmd + [path], capture_output=True, text=True, env=env, timeout=60,
                          cwd=os.path.dirname(path))  # not /app, which holds v1
    return proc.returncode, proc.stdout


mismatches = 0
with tempfile.TemporaryDirectory() as tmp:
    for k in range(runs):
        path = os.path.join(tmp, f"{k}.log")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("\n".join(line_for(rng) for _ in range(rng.randint(5, 25))) + "\n")
        query = rng.choice(["not exists(nope)", rand_query(rng), rand_query(rng)])
        args = rand_options(rng) + [query]
        expected = run(["dashq", *args], path)
        got = run([sys.executable, "-m", "logq", *args], path)
        if expected != got:
            mismatches += 1
            if mismatches <= 8:
                print(f"MISMATCH args={args}\n  dashq={expected!r}\n  logq ={got!r}\n")
print(f"{runs} CLI runs, {mismatches} mismatches")
