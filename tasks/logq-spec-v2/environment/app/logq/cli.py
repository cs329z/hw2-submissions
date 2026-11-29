"""Command-line interface: `logq QUERY [FILE]` (spec v1)."""

from __future__ import annotations

import json
import sys

from . import compile
from .errors import QueryError

USAGE = "usage: logq QUERY [FILE]"


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args or len(args) > 2:
        print(USAGE, file=sys.stderr)
        return 1
    try:
        query = compile(args[0])
    except QueryError as error:
        print(f"logq: error: {error}", file=sys.stderr)
        return 1

    stream = open(args[1], encoding="utf-8") if len(args) == 2 else sys.stdin
    try:
        for line in stream:
            line = line.rstrip("\n")
            if not line.strip():
                continue
            if query.matches(json.loads(line)):
                print(line)
    finally:
        if stream is not sys.stdin:
            stream.close()
    return 0
