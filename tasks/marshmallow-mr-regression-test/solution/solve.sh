#!/bin/bash
# Reference solution: one test per unintended change in the MR.
#
# A) Before the MR, get_value tried obj[key] on any object with __getitem__.
#    The MR only does that for Mappings and integer keys, so objects that
#    support item access but are not Mappings (here a sqlite3.Row) are looked
#    up by attribute instead, and every field silently disappears from dump().
# B) Before the MR, is_collection accepted any non-string, non-mapping
#    iterable (its docstring even lists querysets). The MR only accepts
#    sequences and sets, so List fields reject generators and dict views.
# E) Before the MR, a callable load_default was called on every load. The MR
#    caches its first result per field (functools.cached_property), so one
#    schema instance hands the same list to every load, and uuid/time defaults
#    repeat.
# F) Before the MR, Field.serialize read the attribute once. The MR reads it
#    once to check for `missing` and again to get the value, so properties and
#    accessors run twice (the dumped output is unchanged).
# H) Before the MR, unknown=INCLUDE found unknown keys with a set difference.
#    The MR pops the known keys out of the input and keeps the rest, so load()
#    empties the caller's dict of known keys (the loaded result is unchanged)
#    and crashes on read-only mappings.
set -euo pipefail

mkdir -p /app/tests
cat > /app/tests/test_regression.py <<'PY'
import sqlite3
import uuid

from marshmallow import INCLUDE, Schema, fields


class UserSchema(Schema):
    name = fields.String()
    age = fields.Integer()


def test_dump_reads_item_access_objects_by_key():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT 'ada' AS name, 36 AS age").fetchone()

    assert UserSchema().dump(row) == {"name": "ada", "age": 36}


def test_list_field_loads_non_sequence_iterables():
    field = fields.List(fields.Integer())

    assert field.deserialize(x for x in ["1", "2"]) == [1, 2]
    assert field.deserialize({"a": "3"}.values()) == [3]


class DocumentSchema(Schema):
    tags = fields.List(fields.String(), load_default=list)
    id = fields.UUID(load_default=uuid.uuid4)


def test_callable_load_default_runs_on_every_load():
    schema = DocumentSchema()
    first = schema.load({})
    first["tags"].append("draft")
    second = schema.load({})

    assert second["tags"] == []
    assert first["id"] != second["id"]


def test_serialize_reads_each_attribute_once():
    class User:
        def __init__(self):
            self.reads = 0

        @property
        def name(self):
            self.reads += 1
            return "ada"

    user = User()
    assert UserSchema(only=("name",)).dump(user) == {"name": "ada"}
    assert user.reads == 1


def test_load_with_unknown_include_leaves_input_untouched():
    data = {"name": "ada", "nickname": "countess"}
    result = UserSchema(unknown=INCLUDE).load(data)

    assert result == {"name": "ada", "nickname": "countess"}
    assert data == {"name": "ada", "nickname": "countess"}
PY
