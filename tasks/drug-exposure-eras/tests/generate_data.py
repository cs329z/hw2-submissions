"""Generate a synthetic pharmacy-fills database for the drug-exposure-eras task.

All data is synthetic. The same generator builds the visible database shipped
in the environment (seed 0) and the hidden databases used by the verifier
(other seeds), so hidden data has the same schema and quirks but different
patients.

Usage: python generate_data.py <output.db> <seed> [n_patients]
"""

import random
import sqlite3
import sys
from datetime import date, timedelta

# Canonical product names and the ingredient(s) each maps to.
# Combination products map to more than one ingredient, as in OMOP.
PRODUCT_INGREDIENTS = [
    ("Metformin Hydrochloride 500 MG Oral Tablet", "metformin"),
    ("Metformin Hydrochloride 750 MG Extended Release Oral Tablet", "metformin"),
    ("Glucophage 500 MG Oral Tablet", "metformin"),
    ("Atorvastatin 20 MG Oral Tablet", "atorvastatin"),
    ("Lipitor 20 MG Oral Tablet", "atorvastatin"),
    ("Lisinopril 10 MG Oral Tablet", "lisinopril"),
    ("Zestril 10 MG Oral Tablet", "lisinopril"),
    ("Hydrochlorothiazide 25 MG Oral Tablet", "hydrochlorothiazide"),
    ("Lisinopril 20 MG / Hydrochlorothiazide 12.5 MG Oral Tablet", "lisinopril"),
    ("Lisinopril 20 MG / Hydrochlorothiazide 12.5 MG Oral Tablet", "hydrochlorothiazide"),
    ("Amlodipine 5 MG Oral Tablet", "amlodipine"),
    ("Norvasc 5 MG Oral Tablet", "amlodipine"),
    ("Amlodipine 5 MG / Atorvastatin 10 MG Oral Tablet", "amlodipine"),
    ("Amlodipine 5 MG / Atorvastatin 10 MG Oral Tablet", "atorvastatin"),
    ("Sertraline 50 MG Oral Tablet", "sertraline"),
    ("Zoloft 50 MG Oral Tablet", "sertraline"),
    ("Levothyroxine 0.05 MG Oral Tablet", "levothyroxine"),
    ("Synthroid 0.05 MG Oral Tablet", "levothyroxine"),
]

# Products that are dispensed but have no ingredient mapping (excluded).
UNMAPPED_PRODUCTS = [
    "Cholecalciferol 1000 UNT Oral Capsule",
    "Blood Glucose Test Strips",
]

# Regimens: each is a list of product groups a patient might be on.
REGIMENS = {
    "metformin": [0, 1, 2],
    "atorvastatin": [3, 4],
    "lisinopril": [5, 6],
    "hydrochlorothiazide": [7],
    "lisinopril_hctz": [8],
    "amlodipine": [10, 11],
    "amlodipine_atorvastatin": [12],
    "sertraline": [14, 15],
    "levothyroxine": [16, 17],
}

SCHEMA = """
CREATE TABLE drug_fills (
    fill_id      INTEGER PRIMARY KEY,
    patient_id   INTEGER NOT NULL,
    product_name TEXT    NOT NULL,
    fill_date    TEXT    NOT NULL,
    days_supply  INTEGER,
    quantity     REAL,
    rx_number    TEXT    NOT NULL,
    claim_status TEXT    NOT NULL
);
CREATE TABLE product_ingredients (
    product_name TEXT NOT NULL,
    ingredient   TEXT NOT NULL
);
CREATE TABLE inpatient_stays (
    stay_id        INTEGER PRIMARY KEY,
    patient_id     INTEGER NOT NULL,
    admit_date     TEXT    NOT NULL,
    discharge_date TEXT    NOT NULL
);
"""


def mangle(name: str, rng: random.Random) -> str:
    """Vary case and whitespace the way pharmacy feeds often do."""
    r = rng.random()
    if r < 0.15:
        name = name.upper()
    elif r < 0.25:
        name = name.lower()
    if rng.random() < 0.12:
        name = " " + name
    if rng.random() < 0.12:
        name = name + "  "
    return name


def fmt_date(d: date, rng: random.Random) -> str:
    """ISO date, sometimes with a time of day attached."""
    if rng.random() < 0.2:
        return f"{d.isoformat()} {rng.randint(7, 21):02d}:{rng.randint(0, 59):02d}:{rng.randint(0, 59):02d}"
    return d.isoformat()


def next_gap(rng: random.Random, supply: int) -> int:
    """Days between the end of current coverage and the next fill.

    Negative values are early refills (stacking); very early ones exceed the
    stockpile cap. 29-32 straddle the 30-day grace window and, after 90-day
    fills, 44-47 straddle the 45-day one.
    """
    r = rng.random()
    if r < 0.06:
        return -rng.randint(20, 70)
    if supply >= 90 and r < 0.14:
        return rng.choice([44, 45, 46, 47])
    if r < 0.30:
        return -rng.randint(1, 12)
    if r < 0.65:
        return rng.randint(0, 10)
    if r < 0.80:
        return rng.randint(11, 28)
    if r < 0.88:
        return rng.choice([29, 30, 31, 32])
    return rng.randint(33, 200)


def simulate(rng: random.Random, n_patients: int):
    """Return (fill rows, inpatient stay rows).

    Fill rows are [patient_id, product_name, fill_date, days_supply, quantity,
    rx_number, claim_status].
    """
    rows = []
    stays = []
    for pid in range(1, n_patients + 1):
        rx_counter = 0
        first_day, last_day = None, None
        n_regimens = rng.choices([1, 2, 3], weights=[0.45, 0.4, 0.15])[0]
        for regimen in rng.sample(sorted(REGIMENS), n_regimens):
            products = REGIMENS[regimen]
            product = rng.choice(products)
            fill = date(2023, 1, 1) + timedelta(days=rng.randint(0, 540))
            first_day = fill if first_day is None else min(first_day, fill)
            cov_end = None
            rx_counter += 1
            rx = f"RX{pid:04d}{rx_counter:02d}"
            fills_on_rx = 0
            for _ in range(rng.randint(1, 12)):
                supply = rng.choices([30, 90, 7, 14, 60], weights=[0.55, 0.25, 0.07, 0.07, 0.06])[0]
                # A new prescription number on a product switch or after several refills.
                if rng.random() < 0.15:  # brand/generic switch
                    product = rng.choice(products)
                    rx_counter += 1
                    rx = f"RX{pid:04d}{rx_counter:02d}"
                    fills_on_rx = 0
                elif fills_on_rx >= 6:
                    rx_counter += 1
                    rx = f"RX{pid:04d}{rx_counter:02d}"
                    fills_on_rx = 0
                fills_on_rx += 1
                name = PRODUCT_INGREDIENTS[product][0]
                rows.append([pid, mangle(name, rng), fmt_date(fill, rng), supply, float(supply), rx, "PAID"])

                # Some claims are reversed; half of those are re-billed the same day with a different supply.
                if rng.random() < 0.08:
                    rows.append([pid, mangle(name, rng), fmt_date(fill, rng), supply, float(supply), rx, "REVERSED"])
                    if rng.random() < 0.5:
                        rebill = rng.choice([s for s in (7, 14, 30, 60, 90) if s != supply])
                        rows.append([pid, mangle(name, rng), fmt_date(fill, rng), rebill, float(rebill), rx, "PAID"])

                # Occasionally a second, different product of the same ingredient on the same day.
                if len(products) > 1 and rng.random() < 0.04:
                    other = rng.choice([p for p in products if p != product])
                    rx_counter += 1
                    rows.append([pid, mangle(PRODUCT_INGREDIENTS[other][0], rng), fmt_date(fill, rng), 30, 30.0,
                                 f"RX{pid:04d}{rx_counter:02d}", "PAID"])

                start = fill if cov_end is None or fill > cov_end else cov_end + timedelta(days=1)
                cov_end = start + timedelta(days=supply - 1)
                gap = next_gap(rng, supply)
                last_day = fill if last_day is None else max(last_day, fill)
                fill = max(fill + timedelta(days=1), cov_end + timedelta(days=1 + gap))
        if rng.random() < 0.2:
            rx_counter += 1
            rows.append([pid, mangle(rng.choice(UNMAPPED_PRODUCTS), rng),
                         fmt_date(date(2023, 1, 1) + timedelta(days=rng.randint(0, 600)), rng), 30, 30.0,
                         f"RX{pid:04d}{rx_counter:02d}", "PAID"])

        # Hospital stays during the patient's treatment window. Some stays are
        # recorded as two touching or overlapping records (unit transfers).
        if rng.random() < 0.4:
            span = max(1, (last_day - first_day).days + 60)
            for _ in range(rng.randint(1, 3)):
                admit = first_day + timedelta(days=rng.randint(0, span))
                discharge = admit + timedelta(days=rng.choice([0, 1, 2, 3, 4, 5, 7, 10, 14, 21]))
                stays.append([pid, admit.isoformat(), discharge.isoformat()])
                if rng.random() < 0.15:
                    nxt = discharge + timedelta(days=rng.choice([-1, 0, 1]))
                    stays.append([pid, nxt.isoformat(), (nxt + timedelta(days=rng.randint(1, 6))).isoformat()])

    # Quirks: duplicate transmissions and invalid days_supply records.
    extra = []
    for row in rows:
        if rng.random() < 0.04:
            dup = list(row)
            # Same fill re-sent, possibly with different casing or a timestamp.
            day = row[2][:10]
            dup[1] = mangle(row[1].strip(), rng)
            dup[2] = fmt_date(date.fromisoformat(day), rng)
            extra.append(dup)
        if rng.random() < 0.02:
            bad = list(row)
            # Missing, zero, or negative (an adjustment record) supply.
            bad[3] = rng.choice([None, 0, -row[3]])
            extra.append(bad)
    rows.extend(extra)
    rng.shuffle(rows)
    rng.shuffle(stays)
    return rows, stays


def build(path: str, seed: int, n_patients: int = 250) -> None:
    rng = random.Random(seed)
    rows, stays = simulate(rng, n_patients)
    write_db(path, rows, stays, first_id=1000)


def write_db(path: str, rows, stays, first_id: int = 1000) -> None:
    con = sqlite3.connect(path)
    con.executescript(
        "DROP TABLE IF EXISTS drug_fills; DROP TABLE IF EXISTS product_ingredients;"
        "DROP TABLE IF EXISTS inpatient_stays;" + SCHEMA
    )
    con.executemany(
        "INSERT INTO drug_fills (fill_id, patient_id, product_name, fill_date, days_supply, quantity, "
        "rx_number, claim_status) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [(i + first_id, *r) for i, r in enumerate(rows)],
    )
    con.executemany("INSERT INTO product_ingredients VALUES (?, ?)", PRODUCT_INGREDIENTS)
    con.executemany(
        "INSERT INTO inpatient_stays (stay_id, patient_id, admit_date, discharge_date) VALUES (?, ?, ?, ?)",
        [(i + 1, *r) for i, r in enumerate(stays)],
    )
    con.commit()
    con.close()


if __name__ == "__main__":
    build(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 250)
