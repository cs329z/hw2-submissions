"""Compare the agent's output to the expected output.

Usage: python3 verify.py <output_dir> <expected_dir>
Exit 0 = all three files exactly correct (reward 1); exit 1 = anything else (reward 0).

Strict on content, forgiving on format: row order, column order, surrounding
whitespace, blank lines and header capitalization are ignored. Every code must be
in canonical form and every quantity a plain integer, as section 8 of the rules
requires. Writes a diagnostic breakdown to /logs/verifier/details.json.
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

DETAILS = Path("/logs/verifier/details.json")


def read(path: Path, columns: list[str]) -> Counter:
    """Rows as a multiset of tuples in `columns` order. Raises ValueError on bad input."""
    if not path.is_file():
        raise ValueError(f"missing file {path.name}")
    lines = [l for l in path.read_text().splitlines() if l.strip()]
    if not lines:
        raise ValueError(f"{path.name} is empty")
    reader = csv.reader(lines)
    header = [h.strip().lower() for h in next(reader)]
    if sorted(header) != sorted(columns):
        raise ValueError(f"{path.name}: header {header}, expected columns {columns}")
    idx = [header.index(c) for c in columns]
    rows = Counter()
    for n, row in enumerate(reader, start=2):
        if len(row) != len(header):
            raise ValueError(f"{path.name} line {n}: expected {len(header)} fields, got {len(row)}")
        rows[tuple(row[i].strip() for i in idx)] += 1
    return rows


def compare(name, got: Counter, want: Counter) -> dict:
    missing, extra = want - got, got - want
    return {"file": name, "expected_rows": sum(want.values()), "submitted_rows": sum(got.values()),
            "matching_rows": sum((got & want).values()),
            "missing": sorted(missing.elements())[:25], "extra": sorted(extra.elements())[:25],
            "correct": not missing and not extra}


def main() -> None:
    out, exp = Path(sys.argv[1]), Path(sys.argv[2])
    specs = [("final_stock.csv", ["item", "location", "quantity"]), ("rejected.csv", ["txn_id"]),
             ("backorders.csv", ["txn_id", "item", "location", "quantity"])]
    results, errors = [], []
    for name, cols in specs:
        want = read(exp / name, cols)
        try:
            got = read(out / name, cols)
        except ValueError as e:
            errors.append(str(e))
            continue
        results.append(compare(name, got, want))
    passed = not errors and all(r["correct"] for r in results)
    details = {"passed": passed, "errors": errors, "results": results}
    try:
        DETAILS.parent.mkdir(parents=True, exist_ok=True)
        DETAILS.write_text(json.dumps(details, indent=2))
    except OSError:
        pass
    print(json.dumps(details, indent=2))
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
