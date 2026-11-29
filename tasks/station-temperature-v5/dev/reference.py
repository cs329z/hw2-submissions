"""Independent, deliberately naive reference implementation of docs/reporting.md.

Used only during task development to compute the expected reports in
tests/expected_production.json. It shares no code with the oracle.
"""
from datetime import datetime, timedelta, date


def local_date(observed_at, offset_minutes):
    utc = datetime.strptime(observed_at, "%Y-%m-%dT%H:%M:%SZ")
    return (utc + timedelta(minutes=offset_minutes)).date()


def is_missing(field):
    field = field.strip()
    return field == "" or float(field) == -9999


def report(stations, reading_versions, calibration_versions, request):
    """stations: {id: (unit, offset)}
    reading_versions: iterable of dicts with station_id, observed_at, published_at, status, temperature
    calibration_versions: iterable of dicts with station_id, window_id, valid_from, valid_until,
                          published_at, status, adjustment_c
    """
    as_of = request["as_of"]

    # 1. select reading versions
    latest = {}
    for v in reading_versions:
        if v["published_at"] > as_of:
            continue
        key = (v["station_id"], v["observed_at"])
        if key not in latest or v["published_at"] > latest[key]["published_at"]:
            latest[key] = v
    # 2. select calibration versions
    cal_latest = {}
    for c in calibration_versions:
        if c["published_at"] > as_of:
            continue
        key = (c["station_id"], c["window_id"])
        if key not in cal_latest or c["published_at"] > cal_latest[key]["published_at"]:
            cal_latest[key] = c
    windows = {}
    for (station, _), c in cal_latest.items():
        if c["status"] == "valid":
            windows.setdefault(station, []).append(c)
    for station, ws in windows.items():
        ws.sort(key=lambda c: c["valid_from"])
        for a, b in zip(ws, ws[1:]):
            assert a["valid_until"] <= b["valid_from"], ("overlap", station, a, b)

    # 3. adjust and group by local day
    groups = {}
    for (station, observed_at), v in latest.items():
        if v["status"] != "valid" or is_missing(v["temperature"]):
            continue
        unit, offset = stations[station]
        value = float(v["temperature"].strip())
        if unit == "F":
            value = (value - 32) * 5 / 9
        cover = [c for c in windows.get(station, [])
                 if c["valid_from"] <= observed_at < c["valid_until"]]
        if not cover:
            continue
        assert len(cover) == 1
        value += float(cover[0]["adjustment_c"])
        groups.setdefault((station, local_date(observed_at, offset)), []).append(value)
    means = {k: sum(v) / len(v) for k, v in groups.items()}

    # 4/5. pairs
    start = date.fromisoformat(request["baseline_start"])
    end = date.fromisoformat(request["comparison_start"])
    out = {}
    changes = []
    for station in stations:
        pairs = {}
        for i in range(request["days"]):
            b = means.get((station, start + timedelta(days=i)))
            a = means.get((station, end + timedelta(days=i)))
            if b is not None and a is not None:
                pairs[str(i)] = {"baseline_mean_c": b, "comparison_mean_c": a, "change_c": a - b}
        mc = sum(p["change_c"] for p in pairs.values()) / len(pairs) if pairs else None
        if mc is not None:
            changes.append(mc)
        out[station] = {"pairs": pairs, "mean_change_c": mc}
    return {
        "stations": out,
        "contributing_stations": len(changes),
        "regional_change_c": sum(changes) / len(changes) if changes else None,
    }
