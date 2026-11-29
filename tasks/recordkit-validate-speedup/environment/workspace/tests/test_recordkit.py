import datetime as dt
from enum import Enum, IntEnum

import pytest

from recordkit import Bool, Choice, Date, Float, Int, ListOf, Nested, Schema, Str, ValidationError


class Color(Enum):
    RED = "red"
    GREEN = "green"
    BLUE = "blue"
    CRIMSON = "red"  # alias of RED


class Level(IntEnum):
    LOW = 1
    MID = 2
    HIGH = 3


class Shade(Enum):
    LIGHT = "Light"
    LIGHTER = "LIGHT"


class Loose(Enum):
    A = "a"
    B = "b"

    @classmethod
    def _missing_(cls, value):
        if isinstance(value, str) and value.strip().lower() in ("a", "b"):
            return cls(value.strip().lower())
        return None


def codes(exc):
    return [(e.loc, e.code) for e in exc.errors]


@pytest.mark.parametrize("compile", [True, False])
def test_scalars(compile):
    s = Schema(
        "S",
        {
            "i": Int(min=0, max=10),
            "f": Float(),
            "s": Str(strip=True, max_len=3),
            "b": Bool(),
            "d": Date(),
        },
        compile=compile,
    )
    out = s.validate({"i": " 7 ", "f": "2.5", "s": " ab ", "b": "yes", "d": "2026-01-31"})
    assert out == {"i": 7, "f": 2.5, "s": "ab", "b": True, "d": dt.date(2026, 1, 31)}
    with pytest.raises(ValidationError) as ei:
        s.validate({"i": True, "f": float("nan"), "s": "abcd", "b": 2, "d": "2026-02-30"})
    assert codes(ei.value) == [
        (("i",), "int_type"),
        (("f",), "float_type"),
        (("s",), "str_too_long"),
        (("b",), "bool_type"),
        (("d",), "date_parse"),
    ]


def test_missing_default_nullable_extra():
    s = Schema("S", {"a": Int(), "b": Int(required=False, default=5), "c": Str(nullable=True)}, extra="forbid")
    assert s.validate({"a": 1, "c": None}) == {"a": 1, "b": 5, "c": None}
    with pytest.raises(ValidationError) as ei:
        s.validate({"c": 3, "zz": 1})
    assert codes(ei.value) == [(("a",), "missing"), (("c",), "str_type"), (("zz",), "extra_forbidden")]


def test_choice_exact_and_member():
    f = Choice(Color)
    assert f.check("red") is Color.RED
    assert f.check(Color.BLUE) is Color.BLUE
    assert f.check("green") is Color.GREEN
    with pytest.raises(Exception):
        f.check("RED")  # case-sensitive, values only


def test_choice_type_exact():
    f = Choice(Level)
    assert f.check(2) is Level.MID
    assert f.check(" 3 ") is Level.HIGH  # integer string, all values are ints
    for bad in (True, 2.0, "2.0", Color.RED):
        with pytest.raises(Exception):
            f.check(bad)


def test_choice_case_insensitive_first_member_wins():
    f = Choice(Shade, case_insensitive=True)
    assert f.check("LIGHT") is Shade.LIGHTER  # exact match first
    assert f.check("light") is Shade.LIGHT  # casefold: first in definition order


def test_choice_by_name_includes_aliases():
    f = Choice(Color, by_name=True)
    assert f.check("CRIMSON") is Color.RED
    assert f.check("BLUE") is Color.BLUE
    with pytest.raises(Exception):
        f.check("blue_")


def test_choice_custom_missing():
    f = Choice(Loose)
    assert f.check(" A ") is Loose.A
    with pytest.raises(Exception):
        f.check("c")


def test_choice_error_message():
    s = Schema("S", {"c": Choice(Color)})
    with pytest.raises(ValidationError) as ei:
        s.validate({"c": "purple"})
    assert ei.value.errors[0].msg == "Input should be 'red', 'green' or 'blue'"


@pytest.mark.parametrize("compile", [True, False])
def test_nested_and_lists(compile):
    inner = Schema("Inner", {"x": Int(), "c": Choice(Color, by_name=True)}, compile=compile)
    outer = Schema(
        "Outer",
        {"items": ListOf(Nested(inner), min_items=1), "levels": ListOf(Choice(Level), max_items=2)},
        compile=compile,
    )
    out = outer.validate({"items": [{"x": 1, "c": "RED"}], "levels": [1, "2"]})
    assert out == {"items": [{"x": 1, "c": Color.RED}], "levels": [Level.LOW, Level.MID]}
    with pytest.raises(ValidationError) as ei:
        outer.validate({"items": [{"x": "a", "c": "nope"}, 5], "levels": [1, 2, 3]})
    assert codes(ei.value) == [
        (("items", 0, "x"), "int_type"),
        (("items", 0, "c"), "enum"),
        (("items", 1), "dict_type"),
        (("levels",), "list_too_long"),
    ]


def test_validate_many():
    s = Schema("S", {"c": Choice(Color)})
    res = s.validate_many([{"c": "red"}, {"c": "x"}, "nope"])
    assert res[0] == {"c": Color.RED}
    assert isinstance(res[1], ValidationError) and isinstance(res[2], ValidationError)
    assert codes(res[2]) == [((), "dict_type")]


def test_compiled_matches_interpreted_without_enums():
    fields = {"a": Int(min=1), "b": ListOf(Float(max=10)), "c": Str(required=False, default="z")}
    fast = Schema("S", fields)
    slow = Schema("S", fields, compile=False)
    inputs = [{"a": 3, "b": [1, 2.5]}, {"a": 0, "b": [11, "x", None]}, {"b": (1,)}, {"a": "4", "b": "no"}, []]
    for rec in inputs:
        assert fast.validate_many([rec]) == slow.validate_many([rec])
