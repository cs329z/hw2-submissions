"""Read-only catalog access with optional query accounting."""

import json
import os
import sqlite3
from pathlib import Path


class Catalog:
    def __init__(self, database: Path):
        self._connection = sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)
        self._connection.row_factory = sqlite3.Row

    def __enter__(self):
        self._connection.execute("BEGIN")
        return self

    def __exit__(self, *_):
        self._connection.close()

    def select(self, sql: str, parameters: tuple = ()) -> list[sqlite3.Row]:
        """Run a read and return its result rows; record the count if requested."""
        rows = self._connection.execute(sql, parameters).fetchall()
        if log_path := os.environ.get("CATALOG_QUERY_LOG"):
            with open(log_path, "a", encoding="utf-8") as log:
                log.write(json.dumps({"rows": len(rows)}) + "\n")
        return rows
