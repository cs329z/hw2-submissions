#!/usr/bin/env python3
"""Throughput bench (INTERFACE.md section 6): replay the long sessions in bench/ and time them.

    python tools/bench.py                                   # every session in bench/
    python tools/bench.py bench/session_a.jsonl.gz          # one session
    python tools/bench.py bench/session_a.jsonl.gz --limit 30000    # only its first 30,000 commands

Prints the time spent in process(), the rate, and a digest of all returned events - the
digest is handy for checking that a change did not alter behaviour. There are no expected
results here: the sessions come without the certified outputs.
"""
import argparse
import glob
import gzip
import hashlib
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from harborx import Exchange  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("sessions", nargs="*", help="session files (default: bench/*.jsonl.gz)")
    parser.add_argument("--limit", type=int, help="replay only the first N commands")
    args = parser.parse_args()

    with open(os.path.join(ROOT, "bench", "config.json"), encoding="utf-8") as handle:
        config = json.load(handle)
    for path in args.sessions or sorted(glob.glob(os.path.join(ROOT, "bench", "*.jsonl.gz"))):
        with gzip.open(path, "rt", encoding="utf-8") as handle:
            commands = [json.loads(line) for line in handle]
        if args.limit:
            commands = commands[:args.limit]
        venue = Exchange(config)
        digest = hashlib.sha256()
        spent = 0.0
        for command in commands:
            start = time.perf_counter()
            events = venue.process(command)
            spent += time.perf_counter() - start
            digest.update(json.dumps(events, sort_keys=True, separators=(",", ":")).encode("utf-8"))
        print("%s: %d commands in %.2fs (%.0f commands/s), events digest %s" % (
            os.path.basename(path), len(commands), spent, len(commands) / spent if spent else 0.0,
            digest.hexdigest()[:16]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
