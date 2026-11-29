import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from archive import import_batch, read_archive, read_stations
from calibration import calibrated_readings, import_calibrations, read_calibrations
from comparison import summarize


def main():
    parser = argparse.ArgumentParser(description="Update the station archive and produce a temperature report.")
    for name in ("stations", "readings", "calibrations", "request", "state", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()

    request = json.loads(args.request.read_text(encoding="utf-8"))
    stations = read_stations(args.stations)
    with closing(sqlite3.connect(args.state)) as archive, archive:
        import_batch(archive, args.readings)
        import_calibrations(archive, args.calibrations)
        readings = read_archive(archive, stations, request["as_of"])
        calibrations = read_calibrations(archive, request["as_of"])
        report = summarize(calibrated_readings(readings, calibrations, stations), stations, request)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
