"""Compare one headered CSV part from each run as multisets of parsed rows."""
import csv
import sys
from collections import Counter
from pathlib import Path

HEADER = "order_id,seller_id,seller_name,ship_from_address,registered_address,amount".split(",")


def rows(directory):
    parts = [p for p in Path(directory).iterdir() if not p.name.startswith((".", "_"))]
    if len(parts) != 1 or not parts[0].match("part-*.csv") or not parts[0].is_file():
        raise ValueError(f"Expected one CSV part in {directory}, found {len(parts)} parts")
    with parts[0].open(newline="", encoding="utf-8") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, None) != HEADER:
            raise ValueError("Missing or incorrect CSV header")
        return Counter(map(tuple, reader))


expected, actual = map(rows, sys.argv[1:])
missing = sum((expected - actual).values())
extra = sum((actual - expected).values())
print(f"Expected {sum(expected.values())} rows; missing {missing}, extra {extra}")
sys.exit(0 if expected and not missing and not extra else 1)
