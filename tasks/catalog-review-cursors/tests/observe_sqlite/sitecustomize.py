"""Record SQLite result sets and consumed rows in the CLI subprocess."""

import json
import os
import sqlite3
from contextlib import closing
from functools import cache
from pathlib import Path

LOG = os.environ.get("CATALOG_SQLITE_OBSERVER")
original_connect = sqlite3.connect
pending_commit = os.environ.get("CATALOG_SNAPSHOT_SCRIPT")


def record(*, reads: int = 0, rows: int = 0) -> None:
    if LOG and (reads or rows):
        with open(LOG, "a", encoding="utf-8") as stream:
            stream.write(json.dumps({"reads": reads, "rows": rows}) + "\n")


def commit_after_first_read() -> None:
    global pending_commit
    script = Path(pending_commit)
    pending_commit = None
    with closing(original_connect(os.environ["CATALOG_SNAPSHOT_DATABASE"], timeout=0)) as writer:
        try:
            writer.executescript(script.read_text(encoding="utf-8"))
            outcome = "committed"
        except sqlite3.OperationalError as error:
            if error.sqlite_errorcode not in {sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED}:
                raise
            outcome = "blocked"
    script.with_suffix(".outcome").write_text(outcome, encoding="utf-8")


class ObservedCursor:
    _has_result = False
    _inside_fetch = False

    def execute(self, sql, parameters=(), /):
        self._has_result = False
        cursor = super().execute(sql, parameters)
        self._has_result = cursor.description is not None
        if self._has_result:
            record(reads=1)
            if pending_commit:
                commit_after_first_read()
        return cursor

    def _fetch(self, operation, size_of, *args, **kwargs):
        if self._inside_fetch:
            return operation(*args, **kwargs)
        self._inside_fetch = True
        try:
            result = operation(*args, **kwargs)
            if self._has_result:
                record(rows=size_of(result))
            return result
        finally:
            self._inside_fetch = False

    def fetchone(self):
        return self._fetch(super().fetchone, lambda row: int(row is not None))

    def fetchmany(self, *args, **kwargs):
        return self._fetch(super().fetchmany, len, *args, **kwargs)

    def fetchall(self):
        return self._fetch(super().fetchall, len)

    def __next__(self):
        return self._fetch(super().__next__, lambda _: 1)


class ObservedConnection:
    def cursor(self, factory=sqlite3.Cursor):
        return super().cursor(factory=observed_type(ObservedCursor, factory))

    def execute(self, sql, parameters=(), /):
        return self.cursor().execute(sql, parameters)


@cache
def observed_type(observer, factory):
    return type(observer.__name__, (observer, factory), {})


def connect(database, *args, **kwargs):
    if len(args) >= 5:
        positional = list(args)
        positional[4] = observed_type(ObservedConnection, positional[4])
        return original_connect(database, *positional, **kwargs)
    factory = kwargs.pop("factory", sqlite3.Connection)
    return original_connect(database, *args, factory=observed_type(ObservedConnection, factory), **kwargs)


if LOG:
    sqlite3.connect = connect
    sqlite3.dbapi2.connect = connect
