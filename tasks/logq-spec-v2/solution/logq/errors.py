"""Errors raised by logq."""


class QueryError(Exception):
    """Raised when a filter query cannot be compiled (spec v2 §5)."""

    def __init__(self, message: str, column: int) -> None:
        self.message = message
        self.column = column
        super().__init__(f"column {column}: {message}")
