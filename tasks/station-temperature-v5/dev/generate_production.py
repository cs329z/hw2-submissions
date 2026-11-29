"""Generate the production spool, registry and expected reports for station-temperature-v5.

Development-only script. Run from the task root:

    python dev/generate_production.py

It writes environment/production/ (registry, spool, manifest), tests/followup/ and
tests/expected_production.json. Output is deterministic.
"""
import csv
import json
import random
import shutil
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from reference import report  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PROD = ROOT / "environment" / "production"
SPOOL = PROD / "spool"
TESTS = ROOT / "tests"
FMT = "%Y-%m-%dT%H:%M:%SZ"
READING_COLUMNS = ["station_id", "observed_at", "published_at", "status", "temperature"]
LEGACY_COLUMNS = ["station", "local_time", "reading", "qc"]
CAL_COLUMNS = ["station_id", "window_id", "valid_from", "valid_until", "published_at", "status",
               "adjustment_c"]

rng = random.Random(329)

STATIONS = {
    # id: (unit, utc offset minutes, typical July temperature in Celsius)
    "KSFO-1": ("F", -480, 17.0),
    "del_04": ("C", 330, 33.0),
    "0042": ("C", 0, 21.0),
    "ridge": ("F", -300, 24.0),
    "mawson": ("C", 300, -15.0),
    "nz-chc": ("C", 720, 6.0),
    "eyre": ("C", 570, 12.0),
    "kath": ("C", 345, 24.0),
}
IDS = list(STATIONS)


def ts(dt):
    return dt.strftime(FMT)


def parse(s):
    return datetime.strptime(s, FMT)


def fmt_value(x):
    return f"{x:.1f}"


def temperature(station, when, warming):
    unit, offset, base = STATIONS[station]
    local_hour = ((when + timedelta(minutes=offset)).hour)
    diurnal = 4.0 * (1 if 10 <= local_hour <= 18 else -1)
    c = base + warming + diurnal + rng.uniform(-2.5, 2.5)
    return c * 9 / 5 + 32 if unit == "F" else c


# --------------------------------------------------------------------------- observations
def observation_times(first_day, last_day):
    day = first_day
    while day <= last_day:
        for hour in range(0, 24, 3):
            yield day + timedelta(hours=hour)
        day += timedelta(days=1)


# Each delivery: dict(received_at, readings=[...v2 rows...] or legacy, format, cal=[...], status)
deliveries = []


def add_delivery(received_at, readings=(), calibrations=(), fmt="current", status="accepted",
                 bad_header=False):
    deliveries.append({
        "received_at": received_at, "readings": list(readings), "calibrations": list(calibrations),
        "format": fmt, "status": status, "bad_header": bad_header,
    })


def row(station, observed, published, value, status="valid"):
    return {"station_id": station, "observed_at": ts(observed), "published_at": ts(published),
            "status": status, "temperature": value}


def cal(station, window, start, end, published, adjustment, status="valid"):
    return {"station_id": station, "window_id": window, "valid_from": start, "valid_until": end,
            "published_at": published, "status": status, "adjustment_c": adjustment}


# ---- calibrations: 2024 season windows (published before the season)
cal_2024 = [cal(s, "summer-2024", "2024-06-01T00:00:00Z", "2024-09-01T00:00:00Z",
                "2024-05-31T00:00:00Z", f"{rng.choice([-0.6, -0.3, 0, 0.2, 0.4, 0.8]):g}")
            for s in IDS]
add_delivery(datetime(2024, 5, 31, 12), calibrations=cal_2024, fmt="legacy")

# ---- 2024 legacy daily deliveries (UTC days 2024-06-28 .. 2024-07-09)
baseline_values = {}
day = datetime(2024, 6, 28)
while day <= datetime(2024, 7, 9):
    received = day + timedelta(days=1, hours=6)
    rows = []
    for station in IDS:
        for when in observation_times(day, day):
            if station == "mawson" and day == datetime(2024, 7, 2):
                continue  # station outage: no data at all for that UTC day
            value = fmt_value(temperature(station, when, 0.0))
            baseline_values[station, ts(when)] = value
            rows.append(row(station, when, received, value))
    rng.shuffle(rows)
    add_delivery(received, readings=rows, fmt="legacy")
    day += timedelta(days=1)

# ---- 2024 calibration revision for two stations
add_delivery(datetime(2024, 7, 8, 12), fmt="legacy", calibrations=[
    cal("ridge", "summer-2024", "2024-06-01T00:00:00Z", "2024-09-01T00:00:00Z",
        "2024-07-08T00:00:00Z", "1.5"),
    cal("eyre", "summer-2024", "2024-06-01T00:00:00Z", "2024-09-01T00:00:00Z",
        "2024-07-08T00:00:00Z", "-2"),
])

# ---- 2024 legacy corrections
keys_2024 = sorted(k for k in baseline_values if "2024-07-01" <= k[1][:10] <= "2024-07-09")
picked = rng.sample(keys_2024, 14)
corr1_received = datetime(2024, 7, 15, 6)
corr1 = []
for i, (station, observed) in enumerate(picked[:10]):
    if i < 6:
        corr1.append(row(station, parse(observed), corr1_received,
                         fmt_value(float(baseline_values[station, observed]) + rng.choice([-6, -4, 3, 5, 7]))))
    elif i < 8:
        corr1.append(row(station, parse(observed), corr1_received,
                         baseline_values[station, observed], status="withdrawn"))
    elif i == 8:
        corr1.append(row(station, parse(observed), corr1_received, "-9999"))
    else:
        corr1.append(row(station, parse(observed), corr1_received, ""))
add_delivery(corr1_received, readings=corr1, fmt="legacy")

corr2_received = datetime(2024, 8, 5, 6)
corr2 = [
    # restore one withdrawn reading with a new value
    row(picked[6][0], parse(picked[6][1]), corr2_received,
        fmt_value(float(baseline_values[picked[6]]) + 2)),
    # correct an already corrected reading again
    row(picked[0][0], parse(picked[0][1]), corr2_received,
        fmt_value(float(baseline_values[picked[0]]) - 1)),
]
for station, observed in picked[10:]:
    corr2.append(row(station, parse(observed), corr2_received,
                     fmt_value(float(baseline_values[station, observed]) + 9)))
add_delivery(corr2_received, readings=corr2, fmt="legacy")

# ---- 2025 calibrations (current format for everything from here on)
cal_2025 = [cal(s, "summer-2025", "2025-06-01T00:00:00Z", "2025-09-01T00:00:00Z",
                "2025-05-31T00:00:00Z", f"{rng.choice([-0.5, -0.2, 0, 0.3, 0.6]):g}")
            for s in IDS]
add_delivery(datetime(2025, 5, 31, 12), calibrations=cal_2025)

# ---- 2025 daily deliveries (UTC days 2025-06-28 .. 2025-07-09)
comparison_rows = {}
daily_rows = {}
day = datetime(2025, 6, 28)
while day <= datetime(2025, 7, 9):
    received = day + timedelta(days=1, hours=6)
    rows = []
    for station in IDS:
        for when in observation_times(day, day):
            if station == "eyre" and datetime(2025, 7, 4, 15) <= when < datetime(2025, 7, 5, 15):
                continue  # one full local day missing for eyre (+09:30)
            value = fmt_value(temperature(station, when, rng.uniform(0.5, 2.0)))
            r = row(station, when, when + timedelta(minutes=50), value)
            comparison_rows[station, ts(when)] = r
            rows.append(r)
    rng.shuffle(rows)
    daily_rows[day.date().isoformat()] = rows
    if day == datetime(2025, 7, 3):
        # Rejected delivery: wrong header and Fahrenheit stations sent in Celsius.
        bad = []
        for r in rows:
            r2 = dict(r)
            if STATIONS[r["station_id"]][0] == "F":
                r2["temperature"] = fmt_value((float(r["temperature"]) - 32) * 5 / 9)
            bad.append(r2)
        add_delivery(received, readings=bad, status="rejected", bad_header=True)
        add_delivery(received + timedelta(hours=3), readings=rows)
    else:
        add_delivery(received, readings=rows)
    day += timedelta(days=1)

keys_2025 = sorted(k for k in comparison_rows if "2025-07-01" <= k[1][:10] <= "2025-07-08")


def revise(key, published, delta=None, status="valid", value=None):
    station, observed = key
    if value is None:
        value = fmt_value(float(comparison_rows[key]["temperature"]) + delta)
    return row(station, parse(observed), published, value, status)


sample = rng.sample(keys_2025, 30)
# Out-of-order corrections: X published 07-13 arrives 07-14, Y published 07-12 arrives 07-16.
x_keys, y_only, both = sample[0:6], sample[6:10], sample[0:4]
add_delivery(datetime(2025, 7, 14, 6),
             readings=[revise(k, datetime(2025, 7, 13), rng.choice([-5, 4, 6])) for k in x_keys])
y_rows = [revise(k, datetime(2025, 7, 12), rng.choice([-8, 8, 10])) for k in both + y_only]
add_delivery(datetime(2025, 7, 16, 6), readings=y_rows)
# Withdrawals and missing values
add_delivery(datetime(2025, 7, 18, 6), readings=(
    [revise(k, datetime(2025, 7, 18), status="withdrawn", value=comparison_rows[k]["temperature"])
     for k in sample[10:15]]
    + [revise(sample[15], datetime(2025, 7, 18), value=" -9999.0 "),
       revise(sample[16], datetime(2025, 7, 18), value="  ")]
))
# Withdraw every comparison-window reading of one station on one local day, then restore half.
kath_day = [k for k in keys_2025 if k[0] == "kath"
            and "2025-07-02T18:15:00Z" <= k[1] < "2025-07-03T18:15:00Z"]
add_delivery(datetime(2025, 7, 19, 6), readings=[
    revise(k, datetime(2025, 7, 19), status="withdrawn", value="") for k in kath_day])
add_delivery(datetime(2025, 7, 22, 6), readings=[
    revise(k, datetime(2025, 7, 22), 0.5) for k in kath_day[::2]] + [
    revise(sample[10], datetime(2025, 7, 22), 1.0)])
# Replay of an old daily file and of an old correction file
add_delivery(datetime(2025, 7, 24, 6), readings=daily_rows["2025-07-02"])
add_delivery(datetime(2025, 7, 24, 7), readings=y_rows)  # delayed corrections again

# ---- 2025 calibration revisions
add_delivery(datetime(2025, 7, 10, 6), calibrations=[
    cal("0042", "summer-2025", "2025-06-01T00:00:00Z", "2025-09-01T00:00:00Z",
        "2025-07-10T00:00:00Z", "-1.25")])
# Late-arriving calibration published before the previous one was received
add_delivery(datetime(2025, 7, 23, 6), calibrations=[
    cal("del_04", "summer-2025", "2025-06-01T00:00:00Z", "2025-09-01T00:00:00Z",
        "2025-07-09T00:00:00Z", "2.5")])
# Boundary move plus a new window, in one publication
add_delivery(datetime(2025, 7, 20, 6), calibrations=[
    cal("KSFO-1", "summer-2025", "2025-07-04T00:00:00Z", "2025-09-01T00:00:00Z",
        "2025-07-20T00:00:00Z", "0.3"),
    cal("KSFO-1", "early-2025", "2025-06-01T00:00:00Z", "2025-07-04T00:00:00Z",
        "2025-07-20T00:00:00Z", "-3.5"),
])
# Withdrawal of a window: mawson comparison readings become uncalibrated
add_delivery(datetime(2025, 7, 21, 6), calibrations=[
    cal("mawson", "summer-2025", "2025-06-01T00:00:00Z", "2025-09-01T00:00:00Z",
        "2025-07-21T00:00:00Z", "0", status="withdrawn")])
# Replay of the original 2025 calibration file
add_delivery(datetime(2025, 7, 25, 6), calibrations=cal_2025)

deliveries.sort(key=lambda d: d["received_at"])

# --------------------------------------------------------------------------- write spool
if PROD.exists():
    shutil.rmtree(PROD)
SPOOL.mkdir(parents=True)
with (PROD / "stations.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["station_id", "unit", "utc_offset_minutes"])
    for s, (unit, offset, _) in STATIONS.items():
        w.writerow([s, unit, offset])

manifest = []
for seq, d in enumerate(deliveries, start=1):
    stem = f"{seq:05d}"
    readings_name = f"{stem}-readings.csv"
    cal_name = f"{stem}-calibrations.csv"
    with (SPOOL / readings_name).open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if d["format"] == "legacy":
            w.writerow(LEGACY_COLUMNS)
            for r in d["readings"]:
                unit, offset, _ = STATIONS[r["station_id"]]
                local = parse(r["observed_at"]) + timedelta(minutes=offset)
                assert r["published_at"] == ts(d["received_at"])
                w.writerow([r["station_id"], local.strftime("%Y-%m-%d %H:%M"), r["temperature"],
                            "OK" if r["status"] == "valid" else "WD"])
        else:
            header = list(READING_COLUMNS)
            if d["bad_header"]:
                header[-1] = "temp"
            w.writerow(header)
            for r in d["readings"]:
                assert r["published_at"] <= ts(d["received_at"])
                assert r["observed_at"] <= r["published_at"]
                w.writerow([r[c] for c in READING_COLUMNS])
    with (SPOOL / cal_name).open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(CAL_COLUMNS)
        for c in d["calibrations"]:
            w.writerow([c[k] for k in CAL_COLUMNS])
    manifest.append({
        "seq": seq, "received_at": ts(d["received_at"]), "status": d["status"],
        "readings": readings_name, "readings_format": d["format"], "calibrations": cal_name,
    })
with (SPOOL / "manifest.jsonl").open("w", encoding="utf-8") as f:
    for m in manifest:
        f.write(json.dumps(m) + "\n")

# --------------------------------------------------------------------------- expected reports
stations = {s: (u, o) for s, (u, o, _) in STATIONS.items()}
accepted = [d for d in deliveries if d["status"] == "accepted"]
all_readings = [r for d in accepted for r in d["readings"]]
all_cals = [c for d in accepted for c in d["calibrations"]]

# follow-up deliveries the verifier performs against the production archive
followup_dir = TESTS / "followup"
if followup_dir.exists():
    shutil.rmtree(followup_dir)
followup_dir.mkdir(parents=True)
late_key = picked[11]  # a 2024 baseline reading, corrected again in 2025
followup_readings = [row(late_key[0], parse(late_key[1]), datetime(2025, 8, 20),
                         fmt_value(float(baseline_values[late_key]) - 12))]
followup_cals = [cal("nz-chc", "summer-2024", "2024-06-01T00:00:00Z", "2024-09-01T00:00:00Z",
                     "2025-08-20T00:00:00Z", "3")]
for name, cols, rows in (("readings.csv", READING_COLUMNS, followup_readings),
                         ("calibrations.csv", CAL_COLUMNS, followup_cals)):
    with (followup_dir / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            w.writerow([r[c] for c in cols])

SEASON = {"baseline_start": "2024-07-01", "comparison_start": "2025-07-01", "days": 7}
EARLY = {"baseline_start": "2024-07-01", "comparison_start": "2024-07-05", "days": 4}
historical = [
    ("season before any 2025 revision", SEASON | {"as_of": "2025-07-09T12:00:00Z"}),
    ("season with delayed 07-12 corrections", SEASON | {"as_of": "2025-07-12T12:00:00Z"}),
    ("season with 07-13 corrections", SEASON | {"as_of": "2025-07-13T12:00:00Z"}),
    ("season after withdrawals and boundary move", SEASON | {"as_of": "2025-07-20T12:00:00Z"}),
    ("season after all deliveries", SEASON | {"as_of": "2025-08-01T00:00:00Z"}),
    ("2024 report before calibration revision", EARLY | {"as_of": "2024-07-07T00:00:00Z"}),
    ("2024 report before legacy corrections", EARLY | {"as_of": "2024-07-12T00:00:00Z"}),
    ("2024 report after legacy corrections", EARLY | {"as_of": "2024-08-10T00:00:00Z"}),
]
expected = {"historical": [], "followup": []}
for name, req in historical:
    expected["historical"].append({"name": name, "request": req,
                                   "report": report(stations, all_readings, all_cals, req)})
after_readings = all_readings + followup_readings
after_cals = all_cals + followup_cals
for name, req in (
    ("follow-up visible at later cutoff", SEASON | {"as_of": "2025-09-01T00:00:00Z"}),
    ("follow-up invisible at earlier cutoff", SEASON | {"as_of": "2025-08-01T00:00:00Z"}),
):
    expected["followup"].append({"name": name, "request": req,
                                 "report": report(stations, after_readings, after_cals, req)})
(TESTS / "expected_production.json").write_text(json.dumps(expected, indent=1) + "\n",
                                                encoding="utf-8")

# Summary for the developer
for group in ("historical", "followup"):
    for e in expected[group]:
        r = e["report"]
        print(f"{e['name']:45s} contributing={r['contributing_stations']} "
              f"regional={r['regional_change_c']}")
print(len(deliveries), "deliveries,", sum(len(d["readings"]) for d in deliveries), "reading rows")
