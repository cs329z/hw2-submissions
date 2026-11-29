"""Convert a legacy-format readings file into the current batch format.

Used by operations in 2024 before handing legacy deliveries to run_analysis.py:

    python /app/tools/convert_legacy.py SPOOL_FILE RECEIVED_AT OUTPUT_CSV
"""
import csv
import sys
from pathlib import Path

COLUMNS = ["station_id", "observed_at", "published_at", "status", "temperature"]


def convert(source, received_at, target):
    with Path(source).open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    with Path(target).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(COLUMNS)
        for row in rows:
            observed_at = row["local_time"].replace(" ", "T") + ":00Z"
            status = "valid" if row["qc"] == "OK" else "withdrawn"
            writer.writerow([row["station"], observed_at, received_at, status, row["reading"]])


if __name__ == "__main__":
    convert(*sys.argv[1:4])
