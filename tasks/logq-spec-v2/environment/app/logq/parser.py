"""Parser for the logq filter language (spec v1).

v1 has no operator precedence between `and` and `or`: a chain of them is
evaluated left to right, so `a = 1 or b = 1 and c = 1` means
`(a = 1 or b = 1) and c = 1`.
"""

from __future__ import annotations

from .ast import And, Compare, In, Match, Not, Or
from .errors import QueryError
from .lexer import Token, tokenize

COMPARISON_OPS = {"=", "!=", "<", "<=", ">", ">="}


class Parser:
    def __init__(self, query: str) -> None:
        self.tokens = tokenize(query)
        self.index = 0

    @property
    def current(self) -> Token:
        return self.tokens[self.index]

    def advance(self) -> Token:
        token = self.tokens[self.index]
        if token.kind != "EOF":
            self.index += 1
        return token

    def error(self, token: Token) -> QueryError:
        if token.kind == "EOF":
            return QueryError("unexpected end of query")
        return QueryError(f"unexpected token {token.value!r}")

    def expect(self, kind: str) -> Token:
        if self.current.kind != kind:
            raise self.error(self.current)
        return self.advance()

    def parse(self):
        node = self.parse_chain()
        if self.current.kind != "EOF":
            raise self.error(self.current)
        return node

    def parse_chain(self):
        node = self.parse_term()
        while self.current.kind == "KEYWORD" and self.current.value in ("and", "or"):
            op = self.advance().value
            right = self.parse_term()
            node = And(node, right) if op == "and" else Or(node, right)
        return node

    def parse_term(self):
        token = self.current
        if token.kind == "KEYWORD" and token.value == "not":
            self.advance()
            return Not(self.parse_term())
        if token.kind == "LPAREN":
            self.advance()
            node = self.parse_chain()
            self.expect("RPAREN")
            return node
        if token.kind == "PATH":
            return self.parse_comparison()
        raise self.error(token)

    def parse_comparison(self):
        path = self.advance().value
        token = self.current
        if token.kind == "OP" and token.value in COMPARISON_OPS:
            self.advance()
            return Compare(path, token.value, self.parse_value())
        if token.kind == "OP" and token.value == "~":
            self.advance()
            pattern = self.expect("STRING").value
            return Match(path, pattern)
        if token.kind == "KEYWORD" and token.value == "in":
            self.advance()
            return In(path, self.parse_list())
        raise self.error(token)

    def parse_value(self):
        token = self.current
        if token.kind in ("NUMBER", "STRING"):
            return self.advance().value
        if token.kind == "PATH" and "." not in token.value:
            # Bare words are strings: `level = error`.
            return self.advance().value
        raise self.error(token)

    def parse_list(self) -> tuple:
        self.expect("LBRACKET")
        values = [self.parse_value()]
        while self.current.kind == "COMMA":
            self.advance()
            values.append(self.parse_value())
        self.expect("RBRACKET")
        return tuple(values)


def parse(query: str):
    return Parser(query).parse()
