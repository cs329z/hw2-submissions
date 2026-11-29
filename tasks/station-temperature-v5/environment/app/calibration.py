import csv
from datetime import datetime, timedelta


def import_calibrations(archive, path):
    archive.execute("""
        CREATE TABLE IF NOT EXISTS calibrations (
            station_id TEXT NOT NULL,
            window_id TEXT NOT NULL,
            valid_from TEXT NOT NULL,
            valid_until TEXT NOT NULL,
            published_at TEXT NOT NULL,
            status TEXT NOT NULL,
            adjustment_c TEXT NOT NULL,
            PRIMARY KEY (station_id, window_id)
        )
    """)
    with path.open(encoding="utf-8", newline="") as stream:
        archive.executemany("""
            INSERT OR REPLACE INTO calibrations
            (station_id, window_id, valid_from, valid_until, published_at, status, adjustment_c)
            VALUES (:station_id, :window_id, :valid_from, :valid_until,
                    :published_at, :status, :adjustment_c)
        """, csv.DictReader(stream))


def read_calibrations(archive, as_of):
    rows = archive.execute("""
        SELECT station_id, adjustment_c
        FROM calibrations
        WHERE published_at <= ? AND status = 'valid'
        ORDER BY published_at
    """, (as_of,))
    return {station: float(adjustment) for station, adjustment in rows}


def calibrated_readings(readings, calibrations, stations):
    for station_id, observed_at, temperature in readings:
        _, offset = stations[station_id]
        local = datetime.fromisoformat(observed_at) + timedelta(minutes=offset)
        yield station_id, local.date(), temperature + calibrations.get(station_id, 0)
