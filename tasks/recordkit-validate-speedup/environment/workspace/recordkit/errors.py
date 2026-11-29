"""Error types shared by every validation backend."""

from __future__ import annotations

from typing import Any, NamedTuple

MESSAGES = {
    "missing": "Field required",
    "none_forbidden": "Input should not be None",
    "extra_forbidden": "Extra inputs are not permitted",
    "dict_type": "Input should be a valid dictionary",
    "int_type": "Input should be a valid integer",
    "int_too_small": "Input should be greater than or equal to {min}",
    "int_too_large": "Input should be less than or equal to {max}",
    "float_type": "Input should be a valid number",
    "float_too_small": "Input should be greater than or equal to {min}",
    "float_too_large": "Input should be less than or equal to {max}",
    "str_type": "Input should be a valid string",
    "str_too_short": "String should have at least {min_len} characters",
    "str_too_long": "String should have at most {max_len} characters",
    "bool_type": "Input should be a valid boolean",
    "date_type": "Input should be a valid date",
    "date_parse": "Input should be a valid date in the format YYYY-MM-DD",
    "list_type": "Input should be a valid list",
    "list_too_short": "List should have at least {min_items} items",
    "list_too_long": "List should have at most {max_items} items",
    "enum": "Input should be {expected}",
}


class ErrorDetail(NamedTuple):
    loc: tuple
    code: str
    msg: str


def make_error(loc: tuple, code: str, ctx: dict[str, Any] | None = None) -> ErrorDetail:
    template = MESSAGES[code]
    return ErrorDetail(loc, code, template.format(**ctx) if ctx else template)


class FieldFail(Exception):
    """Raised by ``Field.check`` when a single value is invalid."""

    __slots__ = ("code", "ctx")

    def __init__(self, code: str, ctx: dict[str, Any] | None = None):
        self.code = code
        self.ctx = ctx


class ValidationError(ValueError):
    def __init__(self, schema_name: str, errors: list[ErrorDetail]):
        self.schema_name = schema_name
        self.errors = list(errors)
        super().__init__(str(self))

    def __str__(self) -> str:
        n = len(self.errors)
        lines = [f"{n} validation error{'s' if n != 1 else ''} for {self.schema_name}"]
        for err in self.errors:
            loc = ".".join(str(part) for part in err.loc) or "<root>"
            lines.append(f"  {loc}: {err.msg} [{err.code}]")
        return "\n".join(lines)

    def __eq__(self, other: object) -> bool:
        return (
            isinstance(other, ValidationError)
            and self.schema_name == other.schema_name
            and self.errors == other.errors
        )

    __hash__ = None  # type: ignore[assignment]
