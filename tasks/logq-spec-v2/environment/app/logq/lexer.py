"""Tokenizer for the logq filter language (spec v1)."""

from __future__ import annotations

from dataclasses import dataclass

from .errors import QueryError

KEYWORDS = {"and", "or", "not", "in"}
TWO_CHAR_OPS = {"!=", "<=", ">="}
ONE_CHAR_OPS = {"=", "<", ">", "~"}
PUNCTUATION = {"(": "LPAREN", ")": "RPAREN", "[": "LBRACKET", "]": "RBRACKET", ",": "COMMA"}


@dataclass(frozen=True)
class Token:
    kind: str  # PATH, KEYWORD, NUMBER, STRING, OP, LPAREN, RPAREN, LBRACKET, RBRACKET, COMMA, EOF
    value: object
    pos: int  # 0-based offset into the query


def _is_ident_start(ch: str) -> bool:
    return ch.isascii() and (ch.isalpha() or ch == "_")


def _is_ident_char(ch: str) -> bool:
    return ch.isascii() and (ch.isalnum() or ch == "_")


def tokenize(query: str) -> list[Token]:
    tokens: list[Token] = []
    i = 0
    n = len(query)
    while i < n:
        ch = query[i]
        if ch in " \t":
            i += 1
            continue

        if _is_ident_start(ch):
            start = i
            while i < n and _is_ident_char(query[i]):
                i += 1
            # Dotted field paths such as user.region are a single token.
            while i + 1 < n and query[i] == "." and _is_ident_start(query[i + 1]):
                i += 1
                while i < n and _is_ident_char(query[i]):
                    i += 1
            word = query[start:i]
            if word in KEYWORDS:
                tokens.append(Token("KEYWORD", word, start))
            else:
                tokens.append(Token("PATH", word, start))
            continue

        if ch.isdigit():
            start = i
            while i < n and query[i].isdigit():
                i += 1
            if i + 1 < n and query[i] == "." and query[i + 1].isdigit():
                i += 1
                while i < n and query[i].isdigit():
                    i += 1
                tokens.append(Token("NUMBER", float(query[start:i]), start))
            else:
                tokens.append(Token("NUMBER", int(query[start:i]), start))
            continue

        if ch == '"':
            end = query.find('"', i + 1)
            if end == -1:
                raise QueryError("unterminated string")
            tokens.append(Token("STRING", query[i + 1 : end], i))
            i = end + 1
            continue

        if query[i : i + 2] in TWO_CHAR_OPS:
            tokens.append(Token("OP", query[i : i + 2], i))
            i += 2
            continue
        if ch in ONE_CHAR_OPS:
            tokens.append(Token("OP", ch, i))
            i += 1
            continue
        if ch in PUNCTUATION:
            tokens.append(Token(PUNCTUATION[ch], ch, i))
            i += 1
            continue

        raise QueryError(f"unexpected character {ch!r}")

    tokens.append(Token("EOF", None, n))
    return tokens
