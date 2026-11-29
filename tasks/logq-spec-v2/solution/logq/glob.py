"""Wildcard patterns for the `~` operator, as the dashboard matches them.

The pattern must match the whole value. Both sides are lowercased first, and
matching works on UTF-16 code units (JavaScript string units), so `?` matches
one unit and an emoji needs `??`.
"""

from __future__ import annotations

from functools import lru_cache

from .lexer import StringLiteral

STAR, QUESTION = -1, -2


def utf16_units(text: str) -> list[int]:
    data = text.encode("utf-16-le", "surrogatepass")
    return [int.from_bytes(data[i : i + 2], "little") for i in range(0, len(data), 2)]


def _lower_units(text: str) -> list[int]:
    return [unit for ch in text for unit in utf16_units(_lower(ch))]


def _lower(ch: str) -> str:
    lowered = ch.lower()
    return lowered if len(lowered) == 1 else ch  # keep one character per character


@lru_cache(maxsize=256)
def compile_pattern(pattern: StringLiteral) -> tuple:
    units: list[int] = []
    for index, ch in enumerate(pattern.text):
        if ch == "*" and index not in pattern.literal:
            units.append(STAR)
        elif ch == "?" and index not in pattern.literal:
            units.append(QUESTION)
        else:
            units.extend(_lower_units(ch))
    return tuple(units)


def glob_match(pattern: StringLiteral, text: str) -> bool:
    pat = compile_pattern(pattern)
    units = _lower_units(text)
    matched = [True] + [False] * len(units)  # pattern prefix matches units[:j]
    for p in pat:
        nxt = [False] * (len(units) + 1)
        if p == STAR:
            nxt[0] = matched[0]
        for j in range(1, len(units) + 1):
            if p == STAR:
                nxt[j] = matched[j] or nxt[j - 1]
            elif p == QUESTION:
                nxt[j] = matched[j - 1]
            else:
                nxt[j] = matched[j - 1] and units[j - 1] == p
        matched = nxt
    return matched[-1]
