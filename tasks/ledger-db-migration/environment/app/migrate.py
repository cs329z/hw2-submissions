#!/usr/bin/env python3
"""Migrate a Ledgerly v1 database to the v2 schema.

Usage: python3 /app/migrate.py <v1_db_path> <v2_db_path>

See /app/MIGRATION.md for the rules and /app/schema_v2.sql for the target schema.
"""

import sys


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    raise NotImplementedError("v1 -> v2 migration has not been written yet")


if __name__ == "__main__":
    sys.exit(main(sys.argv))
