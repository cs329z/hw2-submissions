#!/bin/bash
set -euo pipefail

app_dir="${1:-/app}"
prod_dir="${2:-/srv/weather}"

python - "$app_dir" <<'PY'
from pathlib import Path
from sys import argv

archive = Path(argv[1]) / "archive.py"
code = archive.read_text(encoding="utf-8")
code = code.replace("PRIMARY KEY (station_id, observed_at)",
                    "PRIMARY KEY (station_id, observed_at, published_at)")
code = code.replace("INSERT OR REPLACE INTO observations", "INSERT INTO observations")
code = code.replace(
    "VALUES (:station_id, :observed_at, :published_at, :status, :temperature)",
    """VALUES (:station_id, :observed_at, :published_at, :status, :temperature)
            ON CONFLICT (station_id, observed_at, published_at) DO NOTHING""",
)
code = code.replace(
    """        SELECT station_id, observed_at, status, temperature
        FROM observations
        WHERE published_at <= ?""",
    """        WITH snapshot AS (
            SELECT station_id, observed_at, MAX(published_at) AS published_at
            FROM observations
            WHERE published_at <= ?
            GROUP BY station_id, observed_at
        )
        SELECT station_id, observed_at, status, temperature
        FROM observations
        INNER JOIN snapshot USING (station_id, observed_at, published_at)""",
)
archive.write_text(code, encoding="utf-8")

calibration = Path(argv[1]) / "calibration.py"
code = calibration.read_text(encoding="utf-8")
code = code.replace("PRIMARY KEY (station_id, window_id)",
                    "PRIMARY KEY (station_id, window_id, published_at)")
code = code.replace("INSERT OR REPLACE INTO calibrations", "INSERT INTO calibrations")
code = code.replace(":published_at, :status, :adjustment_c)",
                    ":published_at, :status, :adjustment_c)\n"
                    "            ON CONFLICT (station_id, window_id, published_at) DO NOTHING")
code = code[:code.index("def read_calibrations(")] + '''def read_calibrations(archive, as_of):
    rows = archive.execute("""
        WITH snapshot AS (
            SELECT station_id, window_id, MAX(published_at) AS published_at
            FROM calibrations
            WHERE published_at <= ?
            GROUP BY station_id, window_id
        )
        SELECT station_id, valid_from, valid_until, adjustment_c
        FROM calibrations
        INNER JOIN snapshot USING (station_id, window_id, published_at)
        WHERE status = 'valid'
    """, (as_of,))
    by_station = {}
    for station_id, valid_from, valid_until, adjustment in rows:
        by_station.setdefault(station_id, []).append((valid_from, valid_until, float(adjustment)))
    return by_station


def calibrated_readings(readings, calibrations, stations):
    for station_id, observed_at, temperature in readings:
        _, offset = stations[station_id]
        for start, end, adjustment in calibrations.get(station_id, ()):
            if start <= observed_at < end:
                local = datetime.fromisoformat(observed_at) + timedelta(minutes=offset)
                yield station_id, local.date(), temperature + adjustment
                break
'''
calibration.write_text(code, encoding="utf-8")
PY

# The 2024 converter treated local station time as UTC. Replace it with one that applies
# the station's offset from the registry.
cat > "$app_dir/tools/convert_legacy.py" <<'CONVERTER'
"""Convert a legacy-format readings file into the current batch format.

    python convert_legacy.py SPOOL_FILE RECEIVED_AT OUTPUT_CSV STATIONS_CSV
"""
import csv
import sys
from datetime import datetime, timedelta
from pathlib import Path

COLUMNS = ["station_id", "observed_at", "published_at", "status", "temperature"]


def convert(source, received_at, target, stations):
    with Path(stations).open(encoding="utf-8", newline="") as stream:
        offsets = {row["station_id"]: int(row["utc_offset_minutes"])
                   for row in csv.DictReader(stream)}
    with Path(source).open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    with Path(target).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(COLUMNS)
        for row in rows:
            local = datetime.strptime(row["local_time"], "%Y-%m-%d %H:%M")
            utc = local - timedelta(minutes=offsets[row["station"]])
            status = "valid" if row["qc"] == "OK" else "withdrawn"
            writer.writerow([row["station"], utc.strftime("%Y-%m-%dT%H:%M:%SZ"), received_at,
                             status, row["reading"]])


if __name__ == "__main__":
    convert(*sys.argv[1:5])
CONVERTER

# The production archive lost superseded versions and holds misdated legacy readings.
# Rebuild it from every accepted delivery in the spool, then swap it into place.
python - "$app_dir" "$prod_dir" <<'PY'
import json
import subprocess
import sys
import tempfile
from pathlib import Path

app, prod = Path(sys.argv[1]), Path(sys.argv[2])
spool = prod / "spool"
rebuilt = prod / "archive.rebuild.sqlite"
rebuilt.unlink(missing_ok=True)
with tempfile.TemporaryDirectory() as work:
    work = Path(work)
    request = work / "request.json"
    request.write_text(json.dumps({"as_of": "2000-01-01T00:00:00Z", "baseline_start": "2000-01-01",
                                   "comparison_start": "2000-02-01", "days": 1}))
    for line in (spool / "manifest.jsonl").read_text(encoding="utf-8").splitlines():
        delivery = json.loads(line)
        if delivery["status"] != "accepted":
            continue
        readings = spool / delivery["readings"]
        if delivery["readings_format"] == "legacy":
            readings = work / "converted.csv"
            subprocess.run([sys.executable, str(app / "tools" / "convert_legacy.py"),
                            str(spool / delivery["readings"]), delivery["received_at"],
                            str(readings), str(prod / "stations.csv")], check=True)
        subprocess.run([sys.executable, str(app / "run_analysis.py"),
                        "--stations", str(prod / "stations.csv"), "--readings", str(readings),
                        "--calibrations", str(spool / delivery["calibrations"]),
                        "--request", str(request), "--state", str(rebuilt),
                        "--output", str(work / "report.json")], check=True)
rebuilt.replace(prod / "archive.sqlite")
PY
