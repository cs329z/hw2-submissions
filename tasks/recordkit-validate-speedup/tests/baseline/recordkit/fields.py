"""Field types.

Scalar fields implement ``check(value)``, which either returns the coerced
value or raises :class:`FieldFail`. ``check`` is the single source of truth for
a field's semantics; every backend must agree with it exactly.

Structural fields (:class:`ListOf`, :class:`Nested`) are walked by the
backends themselves.
"""

from __future__ import annotations

import datetime as _dt
import math
from enum import Enum
from typing import Any

from .errors import FieldFail, make_error

INVALID = object()  # sentinel: "this value produced errors"

_TRUE_STRINGS = frozenset({"true", "1", "yes", "on"})
_FALSE_STRINGS = frozenset({"false", "0", "no", "off"})


def _is_int_string(s: str) -> bool:
    body = s[1:] if s[:1] in ("+", "-") else s
    return body.isascii() and body.isdigit()


class Field:
    """Base class.

    required: when False a missing key is filled with ``default``.
    nullable: when True ``None`` is accepted and passed through unchanged.
    """

    def __init__(self, *, required: bool = True, default: Any = None, nullable: bool = False):
        self.required = required
        self.default = default
        self.nullable = nullable

    def check(self, value: Any) -> Any:  # pragma: no cover - abstract
        raise NotImplementedError

    # Interpreted-backend entry point.
    def validate(self, value: Any, loc: tuple, errors: list) -> Any:
        try:
            return self.check(value)
        except FieldFail as fail:
            errors.append(make_error(loc, fail.code, fail.ctx))
            return INVALID

    def __repr__(self) -> str:
        return f"{type(self).__name__}()"


class Int(Field):
    """Integers. Accepts int (not bool), integral floats and integer strings."""

    def __init__(self, *, min: int | None = None, max: int | None = None, **kw: Any):
        super().__init__(**kw)
        self.min = min
        self.max = max

    def check(self, value: Any) -> int:
        if isinstance(value, bool):
            raise FieldFail("int_type")
        if isinstance(value, int):
            v = int(value)
        elif isinstance(value, float):
            if not math.isfinite(value) or not value.is_integer():
                raise FieldFail("int_type")
            v = int(value)
        elif isinstance(value, str):
            s = value.strip()
            if not _is_int_string(s):
                raise FieldFail("int_type")
            v = int(s)
        else:
            raise FieldFail("int_type")
        if self.min is not None and v < self.min:
            raise FieldFail("int_too_small", {"min": self.min})
        if self.max is not None and v > self.max:
            raise FieldFail("int_too_large", {"max": self.max})
        return v


class Float(Field):
    """Finite floats. Accepts int/float (not bool) and numeric strings."""

    def __init__(self, *, min: float | None = None, max: float | None = None, **kw: Any):
        super().__init__(**kw)
        self.min = min
        self.max = max

    def check(self, value: Any) -> float:
        if isinstance(value, bool):
            raise FieldFail("float_type")
        if isinstance(value, (int, float)):
            v = float(value)
        elif isinstance(value, str):
            try:
                v = float(value.strip())
            except ValueError:
                raise FieldFail("float_type") from None
        else:
            raise FieldFail("float_type")
        if not math.isfinite(v):
            raise FieldFail("float_type")
        if self.min is not None and v < self.min:
            raise FieldFail("float_too_small", {"min": self.min})
        if self.max is not None and v > self.max:
            raise FieldFail("float_too_large", {"max": self.max})
        return v


class Str(Field):
    def __init__(
        self,
        *,
        min_len: int | None = None,
        max_len: int | None = None,
        strip: bool = False,
        **kw: Any,
    ):
        super().__init__(**kw)
        self.min_len = min_len
        self.max_len = max_len
        self.strip = strip

    def check(self, value: Any) -> str:
        if not isinstance(value, str):
            raise FieldFail("str_type")
        v = str(value)
        if self.strip:
            v = v.strip()
        if self.min_len is not None and len(v) < self.min_len:
            raise FieldFail("str_too_short", {"min_len": self.min_len})
        if self.max_len is not None and len(v) > self.max_len:
            raise FieldFail("str_too_long", {"max_len": self.max_len})
        return v


class Bool(Field):
    """Booleans. Also accepts 0/1 ints and common true/false strings."""

    def check(self, value: Any) -> bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, int):
            if value == 0:
                return False
            if value == 1:
                return True
            raise FieldFail("bool_type")
        if isinstance(value, str):
            s = value.strip().casefold()
            if s in _TRUE_STRINGS:
                return True
            if s in _FALSE_STRINGS:
                return False
        raise FieldFail("bool_type")


class Date(Field):
    """Calendar dates. Accepts ``date`` (not ``datetime``) and YYYY-MM-DD strings."""

    def check(self, value: Any) -> _dt.date:
        if isinstance(value, _dt.datetime):
            raise FieldFail("date_type")
        if isinstance(value, _dt.date):
            return value
        if isinstance(value, str):
            s = value.strip()
            if len(s) != 10 or s[4] != "-" or s[7] != "-":
                raise FieldFail("date_parse")
            try:
                return _dt.date.fromisoformat(s)
            except ValueError:
                raise FieldFail("date_parse") from None
        raise FieldFail("date_type")


class Choice(Field):
    """One member of an :class:`enum.Enum`.

    Resolution order (first match wins):

    1. an instance of ``enum_cls`` is returned unchanged;
    2. ``bool`` inputs and members of *other* enums are rejected;
    3. exact value match -- the input's type must be exactly the member
       value's type (so ``1`` never matches ``1.0`` or ``"1"``);
    4. if every member value is an ``int``, an integer string (surrounding
       whitespace and a leading sign allowed) is converted and matched;
    5. if ``case_insensitive``, a ``str`` input matches a ``str`` member value
       when their ``casefold()`` forms are equal;
    6. if ``by_name``, a ``str`` input matches a member *name*, including alias
       names (compared with ``casefold()`` when ``case_insensitive``);
    7. if the enum class overrides ``_missing_``, defer to ``enum_cls(value)``.

    When several members could match within one step, the first one in
    ``enum_cls.__members__`` order wins.
    """

    def __init__(self, enum_cls: type[Enum], *, by_name: bool = False, case_insensitive: bool = False, **kw: Any):
        super().__init__(**kw)
        if not (isinstance(enum_cls, type) and issubclass(enum_cls, Enum)):
            raise TypeError("Choice requires an Enum subclass")
        self.enum_cls = enum_cls
        self.by_name = by_name
        self.case_insensitive = case_insensitive

    def expected(self) -> str:
        values = [repr(m.value) for m in self.enum_cls]
        if len(values) == 1:
            return values[0]
        return ", ".join(values[:-1]) + " or " + values[-1]

    def _has_custom_missing(self) -> bool:
        missing = getattr(self.enum_cls._missing_, "__func__", None)
        return missing is not Enum._missing_.__func__

    def check(self, value: Any) -> Enum:
        enum_cls = self.enum_cls
        if isinstance(value, enum_cls):
            return value
        if isinstance(value, (bool, Enum)):
            raise FieldFail("enum", {"expected": self.expected()})

        members = enum_cls.__members__

        for name, member in members.items():
            mv = member.value
            if type(mv) is type(value) and mv == value:
                return member

        if isinstance(value, str) and all(type(m.value) is int for m in members.values()):
            s = value.strip()
            if _is_int_string(s):
                iv = int(s)
                for name, member in members.items():
                    if member.value == iv:
                        return member

        if isinstance(value, str) and self.case_insensitive:
            folded = value.casefold()
            for name, member in members.items():
                mv = member.value
                if type(mv) is str and mv.casefold() == folded:
                    return member

        if isinstance(value, str) and self.by_name:
            for name, member in members.items():
                if name == value or (self.case_insensitive and name.casefold() == value.casefold()):
                    return member

        if self._has_custom_missing():
            try:
                return enum_cls(value)
            except (ValueError, TypeError):
                pass

        raise FieldFail("enum", {"expected": self.expected()})

    def __repr__(self) -> str:
        return f"Choice({self.enum_cls.__name__})"


class ListOf(Field):
    """A list (or tuple) whose items all satisfy ``item``. Produces a list."""

    def __init__(self, item: Field, *, min_items: int = 0, max_items: int | None = None, **kw: Any):
        super().__init__(**kw)
        self.item = item
        self.min_items = min_items
        self.max_items = max_items

    def validate(self, value: Any, loc: tuple, errors: list) -> Any:
        if not isinstance(value, (list, tuple)):
            errors.append(make_error(loc, "list_type"))
            return INVALID
        n = len(value)
        if n < self.min_items:
            errors.append(make_error(loc, "list_too_short", {"min_items": self.min_items}))
            return INVALID
        if self.max_items is not None and n > self.max_items:
            errors.append(make_error(loc, "list_too_long", {"max_items": self.max_items}))
            return INVALID
        out = []
        ok = True
        item = self.item
        for i, raw in enumerate(value):
            v = run_field(item, raw, loc + (i,), errors)
            if v is INVALID:
                ok = False
            else:
                out.append(v)
        return out if ok else INVALID

    def __repr__(self) -> str:
        return f"ListOf({self.item!r})"


class Nested(Field):
    """A nested record validated against another :class:`~recordkit.Schema`."""

    def __init__(self, schema: Any, **kw: Any):
        super().__init__(**kw)
        self.schema = schema

    def validate(self, value: Any, loc: tuple, errors: list) -> Any:
        before = len(errors)
        out = self.schema._interpreted_record(value, loc, errors)
        return INVALID if len(errors) != before else out

    def __repr__(self) -> str:
        return f"Nested({self.schema.name})"


def run_field(field: Field, value: Any, loc: tuple, errors: list) -> Any:
    """Validate one present value, handling ``None`` uniformly."""
    if value is None:
        if field.nullable:
            return None
        errors.append(make_error(loc, "none_forbidden"))
        return INVALID
    return field.validate(value, loc, errors)
