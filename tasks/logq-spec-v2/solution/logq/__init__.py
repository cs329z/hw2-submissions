"""logq: filter JSON log records with a small query language.

    >>> import logq
    >>> f = logq.compile('level = error and status >= 500')
    >>> f.matches({"level": "error", "status": 503})
    True
"""

from __future__ import annotations

from .errors import QueryError
from .evaluator import evaluate
from .parser import parse

__all__ = ["Filter", "QueryError", "compile", "matches"]
__version__ = "2.0.0"
SPEC_VERSION = 2


class Filter:
    """A compiled query that can be matched against many records."""

    def __init__(self, query: str) -> None:
        self.query = query
        self._tree = parse(query)

    def matches(self, record: dict) -> bool:
        return evaluate(self._tree, record)

    def __repr__(self) -> str:
        return f"Filter({self.query!r})"


def compile(query: str) -> Filter:  # noqa: A001 - mirrors re.compile
    """Compile `query`, raising QueryError if it is not valid."""
    return Filter(query)


def matches(query: str, record: dict) -> bool:
    """Compile `query` and test it against one record."""
    return compile(query).matches(record)
