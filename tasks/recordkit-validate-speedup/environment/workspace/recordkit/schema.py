"""Schemas: an ordered mapping of field names to fields."""

from __future__ import annotations

from typing import Any, Iterable

from .errors import ValidationError, make_error
from .fields import INVALID, Field, run_field


class Schema:
    """Validate and coerce dict records.

    ``extra`` controls unknown keys: ``"ignore"`` drops them, ``"forbid"``
    reports an ``extra_forbidden`` error for each one (after field errors, in
    the record's key order).

    Output dicts contain the schema's fields in declaration order. A missing
    non-required field is filled with its ``default``.
    """

    def __init__(self, name: str, fields: dict[str, Field], *, extra: str = "ignore", compile: bool = True):
        if extra not in ("ignore", "forbid"):
            raise ValueError("extra must be 'ignore' or 'forbid'")
        self.name = name
        self.fields = dict(fields)
        self.extra = extra
        self.compile = compile
        self._validator = None

    # ------------------------------------------------------------------ public
    def validate(self, record: Any) -> dict:
        out, errors = self._get_validator()(record)
        if errors:
            raise ValidationError(self.name, errors)
        return out

    def validate_many(self, records: Iterable[Any]) -> list:
        """Validate many records.

        Returns one item per input: the output dict, or a
        :class:`ValidationError` describing why that record was rejected.
        """
        run = self._get_validator()
        name = self.name
        results = []
        for record in records:
            out, errors = run(record)
            results.append(ValidationError(name, errors) if errors else out)
        return results

    # ---------------------------------------------------------------- backends
    def _get_validator(self):
        if self._validator is None:
            self._validator = self._build_validator()
        return self._validator

    def _build_validator(self):
        if self.compile:
            from ._compiler import UnsupportedField, compile_schema

            try:
                return compile_schema(self)
            except UnsupportedField:
                pass
        return self._interpreted

    def _interpreted(self, record: Any) -> tuple[dict, list]:
        errors: list = []
        out = self._interpreted_record(record, (), errors)
        return out, errors

    def _interpreted_record(self, record: Any, loc: tuple, errors: list) -> Any:
        if not isinstance(record, dict):
            errors.append(make_error(loc, "dict_type"))
            return INVALID
        out = {}
        for key, field in self.fields.items():
            floc = loc + (key,)
            if key in record:
                value = run_field(field, record[key], floc, errors)
                if value is not INVALID:
                    out[key] = value
            elif field.required:
                errors.append(make_error(floc, "missing"))
            else:
                out[key] = field.default
        if self.extra == "forbid":
            for key in record:
                if key not in self.fields:
                    errors.append(make_error(loc + (key,), "extra_forbidden"))
        return out

    def __repr__(self) -> str:
        return f"Schema({self.name!r}, {len(self.fields)} fields)"
