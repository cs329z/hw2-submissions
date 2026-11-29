"""Tokenizer for the logq filter language (spec v2 §1)."""

from __future__ import annotations

from dataclasses import dataclass

from .errors import QueryError

KEYWORDS = {"and", "or", "not", "in", "true", "false"}
TWO_CHAR_OPS = {"!=", "<=", ">="}
ONE_CHAR_OPS = {"=", "<", ">", "~"}
PUNCTUATION = {"(": "LPAREN", ")": "RPAREN", "[": "LBRACKET", "]": "RBRACKET", ",": "COMMA"}
SUFFIXES = {"ms": 1, "s": 1000, "m": 60_000, "h": 3_600_000}
SIMPLE_ESCAPES = {'"': '"', "\\": "\\", "n": "\n", "t": "\t"}


@dataclass(frozen=True)
class StringLiteral:
    """A string literal. `literal` holds the indexes of `*`/`?` written as `\\*`/`\\?`."""

    text: str
    literal: frozenset = frozenset()


@dataclass(frozen=True)
class Token:
    kind: str  # PATH, KEYWORD, NUMBER, STRING, OP, LPAREN, RPAREN, LBRACKET, RBRACKET, COMMA, EOF
    value: object
    column: int  # 1-based, in UTF-16 code units


def _is_ident_start(ch: str) -> bool:
    return ch.isascii() and (ch.isalpha() or ch == "_")


def _is_ident_char(ch: str) -> bool:
    return ch.isascii() and (ch.isalnum() or ch == "_")


def _is_digit(ch: str) -> bool:
    return "0" <= ch <= "9"


def columns(query: str) -> list[int]:
    """cols[i] is the column of query[i]; cols[len(query)] is one past the end.

    Columns are JavaScript string positions: UTF-16 code units, so a
    character outside the Basic Multilingual Plane (an emoji) is two columns.
    """
    cols = [1]
    for ch in query:
        cols.append(cols[-1] + (2 if ord(ch) > 0xFFFF else 1))
    return cols


def tokenize(query: str) -> list[Token]:
    tokens: list[Token] = []
    cols = columns(query)
    i = 0
    n = len(query)
    while i < n:
        ch = query[i]
        column = cols[i]
        if ch in " \t":
            i += 1
            continue

        if _is_ident_start(ch):
            start = i
            while i < n and _is_ident_char(query[i]):
                i += 1
            while i + 1 < n and query[i] == "." and _is_ident_start(query[i + 1]):
                i += 1
                while i < n and _is_ident_char(query[i]):
                    i += 1
            word = query[start:i]
            if "." not in word and word.lower() in KEYWORDS:
                tokens.append(Token("KEYWORD", word.lower(), column))
            else:
                tokens.append(Token("PATH", word, column))
            continue

        if _is_digit(ch) or (ch == "-" and i + 1 < n and _is_digit(query[i + 1])):
            value, i = _read_number(query, i, cols)
            tokens.append(Token("NUMBER", value, column))
            continue

        if ch == '"':
            value, i = _read_string(query, i, cols)
            tokens.append(Token("STRING", value, column))
            continue

        if query[i : i + 2] in TWO_CHAR_OPS:
            tokens.append(Token("OP", query[i : i + 2], column))
            i += 2
            continue
        if ch in ONE_CHAR_OPS:
            tokens.append(Token("OP", ch, column))
            i += 1
            continue
        if ch in PUNCTUATION:
            tokens.append(Token(PUNCTUATION[ch], ch, column))
            i += 1
            continue

        raise QueryError(f"unexpected character {ch!r}", column)

    tokens.append(Token("EOF", None, cols[n]))
    return tokens


def _read_number(query: str, start: int, cols: list[int]):
    n = len(query)
    i = start + 1 if query[start] == "-" else start
    while i < n and _is_digit(query[i]):
        i += 1
    if i < n and query[i] == ".":
        if i + 1 < n and _is_digit(query[i + 1]):
            i += 1
            while i < n and _is_digit(query[i]):
                i += 1
        else:
            raise QueryError("invalid number", cols[start])
    text = query[start:i]

    multiplier = 1
    if i < n and _is_ident_char(query[i]):
        end = i
        while end < n and _is_ident_char(query[end]):
            end += 1
        suffix = query[i:end]
        if suffix not in SUFFIXES:
            raise QueryError("invalid number", cols[start])
        multiplier = SUFFIXES[suffix]
        i = end
    if i < n and (_is_ident_char(query[i]) or query[i] == "."):
        raise QueryError("invalid number", cols[start])

    return float(text) * multiplier, i


def _read_string(query: str, start: int, cols: list[int]):
    n = len(query)
    i = start + 1
    chars: list[str] = []
    literal: set[int] = set()
    while True:
        if i >= n:
            raise QueryError("unterminated string", cols[start])
        ch = query[i]
        if ch == '"':
            return StringLiteral("".join(chars), frozenset(literal)), i + 1
        if ch == "\\":
            if i + 1 >= n:
                raise QueryError("unterminated string", cols[start])
            escaped = query[i + 1]
            if escaped in SIMPLE_ESCAPES:
                chars.append(SIMPLE_ESCAPES[escaped])
            elif escaped in "*?":
                literal.add(len(chars))
                chars.append(escaped)
            else:
                raise QueryError(f"invalid escape '\\{escaped}'", cols[i])
            i += 2
            continue
        chars.append(ch)
        i += 1
