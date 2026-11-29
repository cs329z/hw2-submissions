"""Evaluates a parsed filter against one log record (spec v1)."""

from __future__ import annotations

import operator

from .ast import And, Compare, In, Match, Not, Or
from .glob import glob_match

OPERATORS = {
    "=": operator.eq,
    "!=": operator.ne,
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge,
}


def lookup(record: dict, path: str):
    """Follow a dotted path into nested objects. Returns None when absent."""
    current = record
    for key in path.split("."):
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current


def evaluate(node, record: dict) -> bool:
    if isinstance(node, And):
        return evaluate(node.left, record) and evaluate(node.right, record)
    if isinstance(node, Or):
        return evaluate(node.left, record) or evaluate(node.right, record)
    if isinstance(node, Not):
        return not evaluate(node.operand, record)
    if isinstance(node, Compare):
        value = lookup(record, node.path)
        if value is None:
            return node.op == "!="
        try:
            return bool(OPERATORS[node.op](value, node.value))
        except TypeError:
            return False
    if isinstance(node, Match):
        value = lookup(record, node.path)
        return isinstance(value, str) and glob_match(node.pattern, value)
    if isinstance(node, In):
        value = lookup(record, node.path)
        return value is not None and value in node.values
    raise TypeError(f"unknown node {node!r}")
