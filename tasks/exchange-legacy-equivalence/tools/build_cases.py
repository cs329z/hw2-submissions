"""Build tests/fuzz_cases.json.gz: random command logs with the reference outputs.

usage: python tools/build_cases.py [n_logs] [first_seed]
"""
import copy
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "solution"))

from fuzz import FUZZ_CONFIGS, gen_log, run_log     # noqa: E402
from harborx import Exchange                        # noqa: E402


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    first = int(sys.argv[2]) if len(sys.argv) > 2 else 70000
    logs = []
    for seed in range(first, first + n):
        index = seed % len(FUZZ_CONFIGS)
        config = FUZZ_CONFIGS[index]
        commands = gen_log(seed, copy.deepcopy(config), Exchange)
        expected = run_log(Exchange, config, commands, fail_over=False)     # rule 19.2: fail-over is invisible
        assert run_log(Exchange, config, commands) == expected, seed
        logs.append({"seed": seed, "config": index, "commands": commands, "expected": expected})
    payload = {"configs": FUZZ_CONFIGS, "logs": logs}
    path = os.path.join(ROOT, "tests", "fuzz_cases.json.gz")
    with gzip.GzipFile(path, "wb", mtime=0) as raw:
        raw.write(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    print("wrote %s: %d logs, %d commands, %d bytes" % (
        path, len(logs), sum(len(l["commands"]) for l in logs), os.path.getsize(path)))


if __name__ == "__main__":
    main()
