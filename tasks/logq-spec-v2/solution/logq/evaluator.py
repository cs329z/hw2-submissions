"""Evaluates a parsed filter against one log record, as the dashboard does.

The dashboard's engine is TypeScript, and these JavaScript behaviors show
through:
- `exists(path)` is `key in obj`, so it is true for a key set to null, while
  comparisons treat null like a missing field.
- A number and a string compare as numbers when JavaScript `Number(string)`
  is a number (surrounding whitespace is ignored; `5e2`, `+5`, `.5`, `0x1f`
  and `Infinity` are numbers), except that a blank string is not a number.
- All numbers are doubles.
- Strings order by UTF-16 code units.
- `!=` on an array is `arr.some(e => !eq(e, v))`: true when any element
  differs, false for an empty array.
"""

from __future__ import annotations

import math
import operator
import re

from .ast import And, Compare, Exists, In, Match, Not, Or
from .glob import glob_match, utf16_units

MISSING = object()
ORDERING = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge}

JS_SPACE = "\t\n\v\f\r                  　﻿"
DECIMAL = re.compile(r"[+-]?([0-9]+\.?[0-9]*|\.[0-9]+)([eE][+-]?[0-9]+)?")
PREFIXED = {re.compile(r"0[xX][0-9a-fA-F]+"): 16, re.compile(r"0[oO][0-7]+"): 8, re.compile(r"0[bB][01]+"): 2}


def lookup(record: dict, path: str):
    """Return (value, present). `present` is JavaScript `key in obj` at the last step."""
    current = record
    for key in path.split("."):
        if not isinstance(current, dict) or key not in current:
            return MISSING, False
        current = current[key]
    return current, True


def js_number(text: str):
    """JavaScript Number(text), or None where it would be NaN or the string is blank."""
    t = text.strip(JS_SPACE)
    if not t:
        return None
    if t in ("Infinity", "+Infinity"):
        return math.inf
    if t == "-Infinity":
        return -math.inf
    for pattern, base in PREFIXED.items():
        if pattern.fullmatch(t):
            return float(int(t[2:], base))
    if DECIMAL.fullmatch(t):
        return float(t)
    return None


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _scalar(value) -> bool:
    return isinstance(value, (str, int, float))  # bool is an int subclass


def _numbers(a, b):
    if _is_number(a) and _is_number(b):
        return float(a), float(b)
    if _is_number(a) and isinstance(b, str):
        nb = js_number(b)
        return None if nb is None else (float(a), nb)
    if isinstance(a, str) and _is_number(b):
        na = js_number(a)
        return None if na is None else (na, float(b))
    return None


def _equal(value, literal) -> bool:
    if not _scalar(value):
        return False
    if isinstance(value, bool) or isinstance(literal, bool):
        return isinstance(value, bool) and isinstance(literal, bool) and value == literal
    if isinstance(value, str) and isinstance(literal, str):
        return value == literal
    pair = _numbers(value, literal)
    return pair is not None and pair[0] == pair[1]


def _ordered(value, op: str, literal) -> bool:
    if not _scalar(value) or isinstance(value, bool) or isinstance(literal, bool):
        return False
    if isinstance(value, str) and isinstance(literal, str):
        return ORDERING[op](utf16_units(value), utf16_units(literal))
    pair = _numbers(value, literal)
    return pair is not None and ORDERING[op](*pair)


def _any(value, predicate) -> bool:
    if isinstance(value, list):
        return any(_scalar(e) and predicate(e) for e in value)
    return _scalar(value) and predicate(value)


def evaluate(node, record: dict) -> bool:
    if isinstance(node, And):
        return evaluate(node.left, record) and evaluate(node.right, record)
    if isinstance(node, Or):
        return evaluate(node.left, record) or evaluate(node.right, record)
    if isinstance(node, Not):
        return not evaluate(node.operand, record)
    if isinstance(node, Exists):
        return lookup(record, node.path)[1]

    value, present = lookup(record, node.path)
    if not present or value is None:
        return False
    if isinstance(node, Compare):
        if node.op == "=":
            return _any(value, lambda v: _equal(v, node.value))
        if node.op == "!=":
            if isinstance(value, list):
                return any(not _equal(e, node.value) for e in value)
            return not _equal(value, node.value)
        return _any(value, lambda v: _ordered(v, node.op, node.value))
    if isinstance(node, In):
        return _any(value, lambda v: any(_equal(v, lit) for lit in node.values))
    if isinstance(node, Match):
        return _any(value, lambda v: isinstance(v, str) and glob_match(node.pattern, v))
    raise TypeError(f"unknown node {node!r}")
