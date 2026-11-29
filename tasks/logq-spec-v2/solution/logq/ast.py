"""Syntax tree nodes for compiled filters."""

from __future__ import annotations

from dataclasses import dataclass

from .lexer import StringLiteral


@dataclass(frozen=True)
class Compare:
    path: str
    op: str  # one of = != < <= > >=
    value: object  # int, float, str or bool


@dataclass(frozen=True)
class Match:
    path: str
    pattern: StringLiteral


@dataclass(frozen=True)
class In:
    path: str
    values: tuple


@dataclass(frozen=True)
class Exists:
    path: str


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
