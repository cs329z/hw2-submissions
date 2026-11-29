"""Syntax tree nodes for compiled filters."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Compare:
    path: str
    op: str  # one of = != < <= > >=
    value: object


@dataclass(frozen=True)
class Match:
    path: str
    pattern: str


@dataclass(frozen=True)
class In:
    path: str
    values: tuple


@dataclass(frozen=True)
class Not:
    operand: object


@dataclass(frozen=True)
class And:
    left: object
    right: object


@dataclass(frozen=True)
class Or:
    left: object
    right: object
