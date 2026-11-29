import csv


def read_stations(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return {
            row["station_id"]: (row["unit"], int(row["utc_offset_minutes"]))
            for row in csv.DictReader(stream)
        }


def import_batch(archive, path):
    archive.execute("""
        CREATE TABLE IF NOT EXISTS observations (
            station_id TEXT NOT NULL,
            observed_at TEXT NOT NULL,
            published_at TEXT NOT NULL,
            status TEXT NOT NULL,
            temperature TEXT NOT NULL,
            PRIMARY KEY (station_id, observed_at)
        )
    """)
    with path.open(encoding="utf-8", newline="") as stream:
        archive.executemany("""
            INSERT OR REPLACE INTO observations
            (station_id, observed_at, published_at, status, temperature)
            VALUES (:station_id, :observed_at, :published_at, :status, :temperature)
        """, csv.DictReader(stream))


def read_archive(archive, stations, as_of):
    candidates = archive.execute("""
        SELECT station_id, observed_at, status, temperature
        FROM observations
        WHERE published_at <= ?
    """, (as_of,))
    for station_id, observed_at, status, field in candidates:
        field = field.strip()
        if status != "valid" or not field or float(field) == -9999:
            continue
        unit, _ = stations[station_id]
        temperature = float(field)
        if unit == "F":
            temperature = (temperature - 32) * 5 / 9
        yield station_id, observed_at, temperature
