"""Parser for the logq filter language (spec v2 §2)."""

from __future__ import annotations

from .ast import And, Compare, Exists, In, Match, Not, Or
from .errors import QueryError
from .lexer import Token, tokenize

COMPARISON_OPS = {"=", "!=", "<", "<=", ">", ">="}
FUNCTIONS = {"exists"}


class Parser:
    def __init__(self, query: str) -> None:
        self.tokens = tokenize(query)  # §5.3: tokenize everything first
        self.index = 0

    @property
    def current(self) -> Token:
        return self.tokens[self.index]

    def peek(self) -> Token:
        return self.tokens[min(self.index + 1, len(self.tokens) - 1)]

    def advance(self) -> Token:
        token = self.tokens[self.index]
        if token.kind != "EOF":
            self.index += 1
        return token

    def error(self, token: Token, message: str | None = None) -> QueryError:
        if token.kind == "EOF":
            return QueryError("unexpected end of query", token.column)
        return QueryError(message or "unexpected token", token.column)

    def expect(self, kind: str) -> Token:
        if self.current.kind != kind:
            raise self.error(self.current)
        return self.advance()

    def is_keyword(self, word: str) -> bool:
        return self.current.kind == "KEYWORD" and self.current.value == word

    def parse(self):
        node = self.parse_or()
        if self.current.kind != "EOF":
            raise self.error(self.current)
        return node

    def parse_or(self):
        node = self.parse_and()
        while self.is_keyword("or"):
            self.advance()
            node = Or(node, self.parse_and())
        return node

    def parse_and(self):
        node = self.parse_not()
        while self.is_keyword("and"):
            self.advance()
            node = And(node, self.parse_not())
        return node

    def parse_not(self):
        if self.is_keyword("not"):
            self.advance()
            return Not(self.parse_not())
        return self.parse_primary()

    def parse_primary(self):
        token = self.current
        if token.kind == "LPAREN":
            self.advance()
            node = self.parse_or()
            self.expect("RPAREN")
            return node
        if token.kind == "PATH":
            if self.peek().kind == "LPAREN":
                return self.parse_function()
            return self.parse_comparison()
        raise self.error(token)

    def parse_function(self):
        name = self.advance()
        if name.value not in FUNCTIONS:
            raise QueryError(f"unknown function {name.value!r}", name.column)
        self.expect("LPAREN")
        path = self.expect("PATH").value
        self.expect("RPAREN")
        return Exists(path)

    def parse_comparison(self):
        path = self.advance().value
        token = self.current
        if token.kind == "OP" and token.value in COMPARISON_OPS:
            self.advance()
            return Compare(path, token.value, self.parse_value())
        if token.kind == "OP" and token.value == "~":
            self.advance()
            pattern = self.current
            if pattern.kind != "STRING":
                raise self.error(pattern, "pattern must be a string")
            self.advance()
            return Match(path, pattern.value)
        if self.is_keyword("in"):
            self.advance()
            return In(path, self.parse_list())
        raise self.error(token)

    def parse_value(self):
        token = self.current
        if token.kind == "NUMBER":
            return self.advance().value
        if token.kind == "STRING":
            return self.advance().value.text
        if token.kind == "KEYWORD" and token.value in ("true", "false"):
            self.advance()
            return token.value == "true"
        if token.kind == "PATH" and "." not in token.value:
            return self.advance().value  # bareword (§2.2)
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
