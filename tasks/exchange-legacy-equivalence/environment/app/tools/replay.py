#!/usr/bin/env python3
"""Replay a JSON-lines command file through the exchange core and print the events.

    python tools/replay.py examples/session.jsonl
    python tools/replay.py my_session.jsonl --config my_config.json

One command per line; blank lines and lines starting with '#' are skipped.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from harborx import Exchange  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("session")
    parser.add_argument("--config", help="venue configuration (default: config/venue.json)")
    args = parser.parse_args()

    config = None
    if args.config:
        with open(args.config, encoding="utf-8") as handle:
            config = json.load(handle)
    venue = Exchange(config)

    with open(args.session, encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            command = json.loads(line)
            print("%3d > %s" % (number, json.dumps(command)))
            for event in venue.process(command):
                print("      %s" % json.dumps(event))
    return 0


if __name__ == "__main__":
    sys.exit(main())
