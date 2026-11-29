"""Schema compiler.

Generates a specialised Python function for a schema so that per-record
validation avoids generic field dispatch. Each scalar field gets an inlined
fast path for the common, already-valid case and falls back to
``Field.check`` (the reference semantics) for everything else, so compiled and
interpreted validation always agree.

Schemas containing a field type the compiler does not know how to emit raise
:class:`UnsupportedField`; ``Schema`` then uses the interpreted backend.
"""

from __future__ import annotations

import datetime as _dt
import itertools
import math

from .errors import FieldFail, make_error
from .fields import INVALID, Bool, Choice, Date, Field, Float, Int, ListOf, Nested, Str

_MISSING = object()


class UnsupportedField(Exception):
    pass


class _Emitter:
    def __init__(self) -> None:
        self.ns: dict = {
            "INVALID": INVALID,
            "MISSING": _MISSING,
            "FieldFail": FieldFail,
            "make_error": make_error,
            "_date": _dt.date,
            "_INF": math.inf,
        }
        self.functions: list[str] = []
        self._ids = itertools.count()
        self._schema_fns: dict[int, str] = {}

    def const(self, obj: object, prefix: str = "C") -> str:
        name = f"{prefix}{next(self._ids)}"
        self.ns[name] = obj
        return name

    def var(self, prefix: str) -> str:
        return f"{prefix}{next(self._ids)}"

    # ----------------------------------------------------------------- records
    def record_function(self, schema) -> str:
        key = id(schema)
        if key in self._schema_fns:
            return self._schema_fns[key]
        fn = f"rec{next(self._ids)}"
        self._schema_fns[key] = fn
        lines = [
            f"def {fn}(record, loc, errors):",
            "    if not isinstance(record, dict):",
            "        errors.append(make_error(loc, 'dict_type'))",
            "        return INVALID",
            "    out = {}",
            "    get = record.get",
        ]
        for name, field in schema.fields.items():
            key_lit = repr(name)
            loc_expr = f"loc + ({key_lit},)"
            lines.append(f"    v = get({key_lit}, MISSING)")
            lines.append("    if v is MISSING:")
            if field.required:
                lines.append(f"        errors.append(make_error({loc_expr}, 'missing'))")
            else:
                lines.append(f"        out[{key_lit}] = {self.const(field.default, 'D')}")
            lines.append("    else:")
            res = self.var("r")
            lines.extend(self.value(field, "v", res, loc_expr, depth=2))
            lines.append(f"        if {res} is not INVALID:")
            lines.append(f"            out[{key_lit}] = {res}")
        if schema.extra == "forbid":
            known = self.const(frozenset(schema.fields), "K")
            lines.append("    for k in record:")
            lines.append(f"        if k not in {known}:")
            lines.append("            errors.append(make_error(loc + (k,), 'extra_forbidden'))")
        lines.append("    return out")
        self.functions.append("\n".join(lines))
        return fn

    # ------------------------------------------------------------------ values
    def value(self, field: Field, src: str, res: str, loc_expr: str, depth: int) -> list[str]:
        """Emit code that assigns the validated ``src`` (or INVALID) to ``res``."""
        pad = "    " * depth
        lines = [f"{pad}if {src} is None:"]
        if field.nullable:
            lines.append(f"{pad}    {res} = None")
        else:
            lines.append(f"{pad}    errors.append(make_error({loc_expr}, 'none_forbidden'))")
            lines.append(f"{pad}    {res} = INVALID")
        lines.append(f"{pad}else:")
        lines.extend(self.present(field, src, res, loc_expr, depth + 1))
        return lines

    def present(self, field: Field, src: str, res: str, loc_expr: str, depth: int) -> list[str]:
        pad = "    " * depth
        if isinstance(field, ListOf):
            return self.list_value(field, src, res, loc_expr, depth)
        if isinstance(field, Nested):
            fn = self.record_function(field.schema)
            before = self.var("n")
            return [
                f"{pad}{before} = len(errors)",
                f"{pad}{res} = {fn}({src}, {loc_expr}, errors)",
                f"{pad}if len(errors) != {before}:",
                f"{pad}    {res} = INVALID",
            ]
        if isinstance(field, Choice):
            return self.choice_value(field, src, res, loc_expr, depth)
        guard = self.fast_guard(field, src)
        f = self.const(field, "F")
        slow = [
            f"{pad}try:",
            f"{pad}    {res} = {f}.check({src})",
            f"{pad}except FieldFail as e:",
            f"{pad}    errors.append(make_error({loc_expr}, e.code, e.ctx))",
            f"{pad}    {res} = INVALID",
        ]
        if guard is None:
            return slow
        return [f"{pad}if {guard}:", f"{pad}    {res} = {src}", f"{pad}else:"] + [
            "    " + line for line in slow
        ]

    def list_value(self, field: ListOf, src: str, res: str, loc_expr: str, depth: int) -> list[str]:
        pad = "    " * depth
        n, acc, ok, idx, item, ires = (self.var(p) for p in ("n", "acc", "ok", "i", "it", "r"))
        item_loc = f"{loc_expr[:-1]} {idx},)" if loc_expr.endswith(",)") else f"{loc_expr} + ({idx},)"
        lines = [
            f"{pad}if not isinstance({src}, (list, tuple)):",
            f"{pad}    errors.append(make_error({loc_expr}, 'list_type'))",
            f"{pad}    {res} = INVALID",
            f"{pad}else:",
            f"{pad}    {n} = len({src})",
            f"{pad}    if {n} < {field.min_items!r}:",
            f"{pad}        errors.append(make_error({loc_expr}, 'list_too_short', {{'min_items': {field.min_items!r}}}))",
            f"{pad}        {res} = INVALID",
        ]
        if field.max_items is not None:
            lines += [
                f"{pad}    elif {n} > {field.max_items!r}:",
                f"{pad}        errors.append(make_error({loc_expr}, 'list_too_long', {{'max_items': {field.max_items!r}}}))",
                f"{pad}        {res} = INVALID",
            ]
        lines += [
            f"{pad}    else:",
            f"{pad}        {acc} = []",
            f"{pad}        {ok} = True",
            f"{pad}        for {idx}, {item} in enumerate({src}):",
        ]
        lines += self.value(field.item, item, ires, item_loc, depth + 3)
        lines += [
            f"{pad}            if {ires} is INVALID:",
            f"{pad}                {ok} = False",
            f"{pad}            else:",
            f"{pad}                {acc}.append({ires})",
            f"{pad}        {res} = {acc} if {ok} else INVALID",
        ]
        return lines

    def choice_value(self, field: Choice, src: str, res: str, loc_expr: str, depth: int) -> list[str]:
        """Enum fields: memoise ``check`` for exact ``str``/``int`` inputs.

        ``Choice.check`` is a pure function of its input unless the enum
        overrides ``_missing_`` (arbitrary user code), so for plain str/int
        inputs its successful result can be cached. With a custom
        ``_missing_`` only the exact-value step (step 3) is precomputed.
        """
        pad = "    " * depth
        enum_cls = field.enum_cls
        by_str: dict = {}
        by_int: dict = {}
        for member in enum_cls.__members__.values():
            mv = member.value
            if type(mv) is str:
                by_str.setdefault(mv, member)
            elif type(mv) is int:
                by_int.setdefault(mv, member)
        cache = _ChoiceCache(field, by_str, by_int, memoise=not field._has_custom_missing())
        cls = self.const(enum_cls, "E")
        c = self.const(cache, "Q")
        t = self.var("t")
        return [
            f"{pad}{t} = type({src})",
            f"{pad}if {t} is {cls}:",
            f"{pad}    {res} = {src}",
            f"{pad}else:",
            f"{pad}    try:",
            f"{pad}        {res} = {c}.resolve({src}, {t})",
            f"{pad}    except FieldFail as e:",
            f"{pad}        errors.append(make_error({loc_expr}, e.code, e.ctx))",
            f"{pad}        {res} = INVALID",
        ]

    def fast_guard(self, field: Field, src: str) -> str | None:
        """Condition under which ``field.check(src)`` would return ``src`` itself."""
        if isinstance(field, Int):
            parts = [f"type({src}) is int"]
            if field.min is not None:
                parts.append(f"{src} >= {field.min!r}")
            if field.max is not None:
                parts.append(f"{src} <= {field.max!r}")
            return " and ".join(parts)
        if isinstance(field, Float):
            parts = [f"type({src}) is float", f"-_INF < {src} < _INF"]
            if field.min is not None:
                parts.append(f"{src} >= {field.min!r}")
            if field.max is not None:
                parts.append(f"{src} <= {field.max!r}")
            return " and ".join(parts)
        if isinstance(field, Str):
            if field.strip:
                return None
            parts = [f"type({src}) is str"]
            if field.min_len is not None:
                parts.append(f"len({src}) >= {field.min_len!r}")
            if field.max_len is not None:
                parts.append(f"len({src}) <= {field.max_len!r}")
            return " and ".join(parts)
        if isinstance(field, Bool):
            return f"type({src}) is bool"
        if isinstance(field, Date):
            return f"type({src}) is _date"
        raise UnsupportedField(f"cannot compile {field!r}")


class _ChoiceCache:
    __slots__ = ("field", "by_str", "by_int", "memoise", "limit")

    def __init__(self, field: Choice, by_str: dict, by_int: dict, memoise: bool, limit: int = 4096):
        self.field = field
        self.by_str = by_str
        self.by_int = by_int
        self.memoise = memoise
        self.limit = limit

    def resolve(self, value, t):
        if t is str:
            table = self.by_str
        elif t is int:
            table = self.by_int
        else:
            return self.field.check(value)
        member = table.get(value, _MISSING)
        if member is not _MISSING:
            return member
        member = self.field.check(value)
        if self.memoise and len(table) < self.limit:
            table[value] = member
        return member


def compile_schema(schema):
    """Return ``run(record) -> (out, errors)`` for ``schema``."""
    em = _Emitter()
    top = em.record_function(schema)
    source = "\n\n".join(em.functions)
    source += (
        "\n\n"
        "def run(record):\n"
        "    errors = []\n"
        f"    out = {top}(record, (), errors)\n"
        "    return out, errors\n"
    )
    code = compile(source, f"<recordkit compiled {schema.name}>", "exec")
    exec(code, em.ns)
    run = em.ns["run"]
    run.__source__ = source
    return run
