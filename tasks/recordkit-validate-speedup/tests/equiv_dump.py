"""Run a fixed battery of schemas + fuzzed inputs through one copy of recordkit
and print a canonical JSON transcript of every result.

    python equiv_dump.py <dir containing the recordkit package> <seed>

The verifier runs this against the pristine original and against the agent's
version and requires byte-identical transcripts.
"""

from __future__ import annotations

import datetime as dt
import json
import random
import os
import sys
from enum import Enum, IntEnum

sys.path.insert(0, sys.argv[1])
sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), "hidden_bench"))

import recordkit  # noqa: E402
from recordkit import Bool, Choice, Date, Float, Int, ListOf, Nested, Schema, Str, ValidationError  # noqa: E402

SEED = int(sys.argv[2])


# --------------------------------------------------------------------- enums
class Color(Enum):
    RED = "red"
    GREEN = "green"
    BLUE = "blue"
    CRIMSON = "red"


class Level(IntEnum):
    LOW = 1
    MID = 2
    HIGH = 3
    DEFAULT = 2


class Mixed(Enum):
    ONE = 1
    ONE_STR = "1"
    TWO = 2
    HALF = 0.5


class Shade(Enum):
    LIGHT = "Light"
    LIGHTER = "LIGHT"
    dark = "dark"
    DARK = "Dark"


class Toggle(Enum):
    ON = True
    OFF = False


class Street(str, Enum):
    STRASSE = "maße"
    AVENUE = "Avenue"


class Loose(Enum):
    A = "a"
    B = "b"
    C = 3

    @classmethod
    def _missing_(cls, value):
        if isinstance(value, str) and value.strip().lower() in ("a", "b"):
            return cls(value.strip().lower())
        if value == 33:
            return cls.C
        return None


class Solo(Enum):
    ONLY = "only"


ENUMS = [Color, Level, Mixed, Shade, Toggle, Street, Loose, Solo]


def choice_variants(enum_cls):
    return [
        Choice(enum_cls),
        Choice(enum_cls, by_name=True),
        Choice(enum_cls, case_insensitive=True),
        Choice(enum_cls, by_name=True, case_insensitive=True),
        Choice(enum_cls, nullable=True, required=False, default=None),
    ]


def build_schemas():
    schemas = []
    for enum_cls in ENUMS:
        for i, f in enumerate(choice_variants(enum_cls)):
            schemas.append(Schema(f"{enum_cls.__name__}{i}", {"v": f}))
            schemas.append(Schema(f"{enum_cls.__name__}{i}L", {"v": ListOf(f, max_items=4)}, extra="forbid"))
    inner = Schema(
        "Inner",
        {
            "c": Choice(Color, by_name=True),
            "lvl": Choice(Level, required=False, default=Level.LOW),
            "n": Int(min=0, max=100),
            "s": Str(strip=True, max_len=5, nullable=True),
        },
        extra="forbid",
    )
    schemas.append(
        Schema(
            "Mixed",
            {
                "id": Int(min=1),
                "shade": Choice(Shade, case_insensitive=True),
                "on": Bool(),
                "when": Date(required=False, default=dt.date(2000, 1, 1)),
                "price": Float(min=0, max=1e6),
                "inner": Nested(inner),
                "inners": ListOf(Nested(inner), min_items=1, max_items=3),
                "tags": ListOf(Choice(Mixed, by_name=True)),
                "street": Choice(Street, by_name=True, case_insensitive=True, nullable=True),
            },
        )
    )
    schemas.append(
        Schema(
            "NoEnum",
            {"a": Int(), "b": Float(nullable=True), "c": ListOf(Str(min_len=1)), "d": Bool(required=False, default=False)},
            extra="forbid",
        )
    )
    schemas.append(Schema("Uncompiled", {"c": Choice(Color, by_name=True), "n": Int()}, compile=False))
    return schemas


# --------------------------------------------------------------------- fuzz
def scalar_pool():
    pool = [
        None, True, False, 0, 1, 2, 3, 33, -1, 10**12, 0.5, 1.0, 2.0, float("nan"), float("inf"),
        "", " ", "1", " 2 ", "+3", "-0", "2.0", "1e3", "x", "yes", "Off", "2026-01-31", "2026-02-30",
        " 2026-12-01 ", "red", "RED", "Red", "crimson", "CRIMSON", "green", "Blue", "BLUE ", "light",
        "Light", "LIGHT", "LiGhT", "dark", "DARK", "Dark", "DaRk", "maße", "MASSE", "masse", "STRASSE",
        "strasse", "avenue", "Avenue", "AVENUE", "a", "A", " b ", "c", "C", "only", "ONLY", "Only",
        "ON", "on", "OFF", "True", "one", "ONE", "ONE_STR", "one_str", "TWO", "HALF", "half", "LOW",
        "low", "DEFAULT", "MID", "mid", "ß", [], {}, (), [1], dt.date(2026, 5, 5),
        dt.datetime(2026, 5, 5, 1, 2), b"red", 1 + 0j,
    ]
    for enum_cls in ENUMS:
        pool.extend(enum_cls.__members__.values())
    return pool


def rand_value(rng, pool, depth=0):
    r = rng.random()
    if depth < 2 and r < 0.12:
        return [rand_value(rng, pool, depth + 1) for _ in range(rng.randint(0, 5))]
    if depth < 2 and r < 0.20:
        return tuple(rand_value(rng, pool, depth + 1) for _ in range(rng.randint(0, 3)))
    if depth < 2 and r < 0.30:
        keys = ["c", "lvl", "n", "s", "x"]
        return {k: rand_value(rng, pool, depth + 1) for k in rng.sample(keys, rng.randint(0, 5))}
    return rng.choice(pool)


def rand_record(rng, schema, pool):
    rec = {}
    for name, field in schema.fields.items():
        if rng.random() < 0.08:
            continue
        if isinstance(field, Nested) and rng.random() < 0.7:
            rec[name] = rand_record(rng, field.schema, pool)
        elif isinstance(field, ListOf) and isinstance(field.item, Nested) and rng.random() < 0.7:
            rec[name] = [rand_record(rng, field.item.schema, pool) for _ in range(rng.randint(0, 4))]
        else:
            rec[name] = rand_value(rng, pool)
    if rng.random() < 0.1:
        rec["extra_key"] = 1
    return rec


# ----------------------------------------------------------------- canonical
def canon(obj):
    if isinstance(obj, ValidationError):
        return ["ERR", obj.schema_name, [[canon(list(e.loc)), e.code, e.msg] for e in obj.errors]]
    if isinstance(obj, Enum):
        return ["ENUM", type(obj).__qualname__, obj.name]
    if isinstance(obj, dict):
        return ["DICT", [[canon(k), canon(v)] for k, v in obj.items()]]
    if isinstance(obj, list):
        return ["LIST", [canon(x) for x in obj]]
    if isinstance(obj, tuple):
        return ["TUPLE", [canon(x) for x in obj]]
    if isinstance(obj, float):
        return ["float", repr(obj)]
    if obj is None or isinstance(obj, (bool, int, str)):
        return [type(obj).__name__, obj if not isinstance(obj, int) or isinstance(obj, bool) else str(obj)]
    return [type(obj).__name__, repr(obj)]


def main():
    rng = random.Random(SEED)
    pool = scalar_pool()
    transcript = []
    for schema in build_schemas():
        records = [rand_record(rng, schema, pool) for _ in range(400)]
        records += [rand_value(rng, pool) for _ in range(20)]
        transcript.append([schema.name, "many", canon(schema.validate_many(records))])
        singles = []
        for rec in records[:60]:
            try:
                singles.append(canon(schema.validate(rec)))
            except ValidationError as exc:
                singles.append(["RAISED", canon(exc), str(exc)])
        transcript.append([schema.name, "single", singles])

    # The benchmark workload itself, including its deliberately invalid rows.
    from workload import Order, make_records

    batch = make_records(3000, SEED + 1)
    transcript.append(["Order", "many", canon(Order.validate_many(batch))])
    # Field.check on its own is public API.
    checks = []
    for enum_cls in ENUMS:
        for f in choice_variants(enum_cls):
            for v in pool:
                try:
                    checks.append(canon(f.check(v)))
                except Exception as exc:  # noqa: BLE001
                    checks.append(["EXC", type(exc).__name__, getattr(exc, "code", None)])
    transcript.append(["check", checks])
    json.dump(transcript, sys.stdout, sort_keys=True)


if __name__ == "__main__":
    main()
