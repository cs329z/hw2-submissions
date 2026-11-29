#!/usr/bin/env python3
"""Replay a JSON-lines command file through harborx and legacy_core and report the first difference.

    python tools/diff_legacy.py my_session.jsonl
    python tools/diff_legacy.py my_session.jsonl --config my_config.json

One command per line; blank lines and lines starting with '#' are skipped. A line
{"type": "$restore"} replaces both venues by venues restored from their own snapshots
(after a JSON round trip), as a fail-over would.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import harborx  # noqa: E402
import legacy_core  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("session")
    parser.add_argument("--config", help="venue configuration (default: config/venue.json)")
    args = parser.parse_args()
    config = None
    if args.config:
        with open(args.config, encoding="utf-8") as handle:
            config = json.load(handle)
    new, old = harborx.Exchange(config), legacy_core.Exchange(config)
    count = 0
    with open(args.session, encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            command = json.loads(line)
            if command.get("type") == "$restore":
                new = harborx.Exchange.restore(config, json.loads(json.dumps(new.snapshot())))
                old = legacy_core.Exchange.restore(config, json.loads(json.dumps(old.snapshot())))
                continue
            count += 1
            got = json.loads(json.dumps(new.process(dict(command))))
            want = json.loads(json.dumps(old.process(dict(command))))
            if got != want:
                print("line %d: events differ for %s" % (number, json.dumps(command)))
                print("  harborx    : %s" % json.dumps(got))
                print("  legacy_core: %s" % json.dumps(want))
                return 1
    print("%d commands, no difference" % count)
    return 0


if __name__ == "__main__":
    sys.exit(main())
