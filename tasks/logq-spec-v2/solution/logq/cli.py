"""Command line: `logq [--count] [--fields LIST] [--sort [-]FIELD] QUERY [FILE ...]`.

Behaves exactly like the dashboard's `dashq`.
"""

from __future__ import annotations

import functools
import io
import re
import sys

from . import compile
from .errors import QueryError
from .evaluator import JS_SPACE, js_number, lookup
from .glob import utf16_units
from .jsjson import js_string, parse, stringify

USAGE = "usage: logq [--count] [--fields LIST] [--sort [-]FIELD] QUERY [FILE ...]"
PATH = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*")


class UsageError(Exception):
    pass


def _parse_args(args):
    count, fields, sort_field, descending = False, None, None, False
    while args and args[0].startswith("--"):
        option = args[0]
        if option == "--count":
            count, args = True, args[1:]
        elif option == "--fields":
            if len(args) < 2:
                raise UsageError(USAGE)
            fields = []
            for name in args[1].split(","):
                name = name.strip(JS_SPACE)
                if not PATH.fullmatch(name):
                    raise UsageError(f'logq: error: invalid field "{name}"')
                fields.append(name)
            args = args[2:]
        elif option == "--sort":
            if len(args) < 2:
                raise UsageError(USAGE)
            name = args[1]
            descending = name.startswith("-")
            if descending:
                name = name[1:]
            if not PATH.fullmatch(name):
                raise UsageError(f'logq: error: invalid field "{args[1]}"')
            sort_field, args = name, args[2:]
        else:
            raise UsageError(USAGE)
    if not args:
        raise UsageError(USAGE)
    return count, fields, sort_field, descending, args


def _lines(name: str):
    # newline="": keep "\r" and split only on "\n", like the dashboard.
    if name == "-":
        yield from io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8", newline="")
        return
    with open(name, encoding="utf-8", newline="") as handle:
        yield from handle


def _sort_number(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        return js_number(value)
    return None


def _compare_by(field):
    """The dashboard's comparator: missing/null last, numbers first, then String(value)."""
    def compare(ra, rb):
        a, a_present = lookup(ra, field)
        b, b_present = lookup(rb, field)
        a_missing, b_missing = not a_present or a is None, not b_present or b is None
        if a_missing or b_missing:
            return 0 if a_missing and b_missing else (1 if a_missing else -1)
        na, nb = _sort_number(a), _sort_number(b)
        if na is not None and nb is not None:
            difference = na - nb  # Infinity - Infinity is NaN: treated as equal
            if difference != difference or difference == 0:
                return 0
            return -1 if difference < 0 else 1
        if na is not None:
            return -1
        if nb is not None:
            return 1
        ua, ub = utf16_units(js_string(a)), utf16_units(js_string(b))
        return (ua > ub) - (ua < ub)
    return compare


def _project(record, fields):
    out = {}
    for name in fields:
        value, present = lookup(record, name)
        if present:
            out[name] = value
    return stringify(out)


def main(argv: list[str] | None = None) -> int:
    try:
        count_only, fields, sort_field, descending, rest = _parse_args(list(sys.argv[1:] if argv is None else argv))
    except UsageError as error:
        print(error, file=sys.stderr)
        return 2
    try:
        query = compile(rest[0])
    except QueryError as error:
        print(f"logq: error: {error}", file=sys.stderr)
        return 2

    def emit(line, record):
        print(line if fields is None else _project(record, fields))

    matched = []
    count = 0
    for name in rest[1:] or ["-"]:
        try:
            for number, line in enumerate(_lines(name), start=1):
                line = line[:-1] if line.endswith("\n") else line
                if not line.strip(JS_SPACE):
                    continue
                try:
                    record = parse(line)
                except ValueError:
                    record = None
                if not isinstance(record, dict):
                    print(f"logq: {name}:{number}: skipping invalid record", file=sys.stderr)
                    continue
                if query.matches(record):
                    count += 1
                    if sort_field is not None:
                        matched.append((line, record))
                    elif not count_only:
                        emit(line, record)
        except OSError:
            sys.stdout.flush()
            print(f"logq: cannot read {name}", file=sys.stderr)
            return 2

    if count_only:
        print(count)
    elif sort_field is not None:
        compare = _compare_by(sort_field)
        if descending:
            order = functools.cmp_to_key(lambda x, y: compare(y[1], x[1]))
        else:
            order = functools.cmp_to_key(lambda x, y: compare(x[1], y[1]))
        for line, record in sorted(matched, key=order):
            emit(line, record)
    return 0 if count else 1
