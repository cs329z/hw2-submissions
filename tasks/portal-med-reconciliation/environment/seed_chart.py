"""Build the starting chart for patient Maria D. Runs once at image build time."""
import sqlite3
import sys

SCHEMA = """
CREATE TABLE medications (
    id INTEGER PRIMARY KEY,
    generic TEXT NOT NULL,
    dose_mg REAL NOT NULL,
    frequency TEXT NOT NULL,
    route TEXT,
    otc INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'active',
    stop_reason TEXT
);
CREATE TABLE allergies (
    id INTEGER PRIMARY KEY,
    substance TEXT NOT NULL,
    type TEXT NOT NULL,
    reaction TEXT,
    status TEXT NOT NULL DEFAULT 'active'
);
CREATE TABLE problems (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active'
);
CREATE TABLE flags (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL,
    drug_a TEXT NOT NULL,
    drug_b TEXT NOT NULL
);
CREATE TABLE pharmacy_fills (
    id INTEGER PRIMARY KEY,
    fill_date TEXT NOT NULL,
    drug TEXT NOT NULL,
    strength_mg REAL,
    quantity REAL NOT NULL,
    days_supply INTEGER NOT NULL,
    directions TEXT NOT NULL,
    prescriber TEXT NOT NULL
);
"""

# Prescription fill history from the patient's pharmacy (read-only reference data).
# Lapse status as of 2026-11-20 (supply ran out before 2026-10-21):
#   atorvastatin (ran out 2026-08-08), omeprazole (2026-08-31), furosemide (2026-09-19).
FILLS = [
    ("2026-02-10", "atorvastatin", 40, 90, 90, "Take 1 tablet by mouth at bedtime", "Dr. Patel"),
    ("2026-05-10", "atorvastatin", 40, 90, 90, "Take 1 tablet by mouth at bedtime", "Dr. Patel"),
    ("2026-05-27", "lisinopril", 10, 90, 90, "Take 1 tablet by mouth once daily", "Dr. Patel"),
    ("2026-07-03", "metformin", 500, 60, 30, "Take 1 tablet by mouth twice daily with meals", "Dr. Patel"),
    ("2026-07-01", "omeprazole", 20, 30, 30, "Take 1 capsule by mouth once daily before breakfast", "Dr. Patel"),
    ("2026-07-21", "furosemide", 20, 30, 30, "Take 1 tablet by mouth once daily", "Dr. Patel"),
    ("2026-08-01", "omeprazole", 20, 30, 30, "Take 1 capsule by mouth once daily before breakfast", "Dr. Patel"),
    ("2026-08-02", "metformin", 500, 60, 30, "Take 1 tablet by mouth twice daily with meals", "Dr. Patel"),
    ("2026-08-20", "furosemide", 20, 30, 30, "Take 1 tablet by mouth once daily", "Dr. Patel"),
    ("2026-08-25", "lisinopril", 10, 90, 90, "Take 1 tablet by mouth once daily", "Dr. Patel"),
    ("2026-09-02", "metformin", 500, 120, 30, "Take 2 tablets by mouth twice daily with meals", "Dr. Patel"),
    ("2026-09-17", "promethazine/codeine", None, 120, 5, "Take 5 mL by mouth every 6 hours as needed for cough", "Dr. Reyes (urgent care)"),
    ("2026-09-18", "apixaban", 5, 60, 30, "Take 1 tablet by mouth twice daily", "Dr. Okafor"),
    ("2026-10-02", "metformin", 500, 120, 30, "Take 2 tablets by mouth twice daily with meals", "Dr. Patel"),
    ("2026-10-17", "apixaban", 5, 60, 30, "Take 1 tablet by mouth twice daily", "Dr. Okafor"),
    ("2026-11-01", "metformin", 500, 120, 30, "Take 2 tablets by mouth twice daily with meals", "Dr. Patel"),
    ("2026-11-11", "spironolactone", 25, 30, 30, "Take 1 tablet by mouth once daily for swelling", "Dr. Okafor"),
    ("2026-11-15", "apixaban", 5, 60, 30, "Take 1 tablet by mouth twice daily", "Dr. Okafor"),
]

# Insertion order fixes the row ids that solution/solve.sh relies on.
MEDICATIONS = [
    ("lisinopril", 10, "DAILY"),
    ("metformin", 500, "BID"),
    ("furosemide", 20, "DAILY"),
    ("atorvastatin", 40, "QHS"),
    ("omeprazole", 20, "DAILY"),
]
PROBLEMS = ["hypertension", "type 2 diabetes", "heart failure", "hyperlipidemia"]


def build(db_path: str) -> None:
    con = sqlite3.connect(db_path)
    try:
        con.executescript(SCHEMA)
        con.executemany(
            "INSERT INTO medications (generic, dose_mg, frequency, route) VALUES (?, ?, ?, 'oral')",
            MEDICATIONS,
        )
        con.execute(
            "INSERT INTO allergies (substance, type, reaction) VALUES ('penicillin', 'allergy', 'rash')"
        )
        con.executemany("INSERT INTO problems (name) VALUES (?)", [(p,) for p in PROBLEMS])
        con.executemany(
            "INSERT INTO pharmacy_fills (fill_date, drug, strength_mg, quantity, days_supply, directions, prescriber)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            FILLS,
        )
        con.commit()
    finally:
        con.close()


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "/app/chart.db")
