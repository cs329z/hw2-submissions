"""Build the starting claims database for the health-claims-queue task.

Usage: python seed_data.py <path/to/claims.db>

Runs once at image build time (the Dockerfile deletes this file afterwards).
Every value is fixed (the generated "routine" claims use a fixed random seed), so the
database is identical on every build.

Benefit rules (copays, coinsurance rates, visit limits, bundling) are not in the
database: they are in plan_policy.md. Prior authorizations, eligibility changes and
fee-schedule updates are not in the database either: they arrive as letters in
/app/inbox/ (environment/inbox/).
"""

from __future__ import annotations

import random
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

PLAN = {
    "plan_id": "NW-SILVER-PPO",
    "name": "Northwind Silver PPO",
    "plan_year": 2026,
    "deductible": "1000.00",
    "family_deductible": "2000.00",
    "oop_max": "3000.00",
    "family_oop_max": "6000.00",
    "timely_filing_days": 90,
}

# code, CPT code, description, allowed amount, prior auth required
FEE_SCHEDULE = [
    ("OV-NEW", "99203", "Office visit, new patient", "180.00", 0),
    ("OV-EST", "99213", "Office visit, established patient", "120.00", 0),
    ("OV-TELE", "98000-98007", "Telehealth visit, synchronous audio-video", "25.00", 0),
    ("PV-ANNUAL", "99385-99397", "Annual preventive exam (age-banded codes)", "220.00", 0),
    ("PV-MAMMO", "77067", "Screening mammogram", "250.00", 0),
    ("LAB-PANEL", "80053", "Comprehensive metabolic panel", "85.00", 0),
    ("XRAY-CHEST", "71046", "Chest X-ray, two views", "140.00", 0),
    ("PT-SESSION", "97110", "Physical therapy session", "110.00", 0),
    ("INJ-JOINT", "20610", "Joint injection, major joint", "180.00", 0),
    ("ER-VISIT", "99284", "Emergency department visit", "1450.00", 0),
    ("CT-ABD", "74160", "CT scan, abdomen", "900.00", 1),
    ("MRI-KNEE", "73721", "MRI, knee", "1200.00", 1),
    ("INFUSION", "96413", "Outpatient infusion therapy", "2300.00", 1),
    ("SURG-ARTHRO", "29881", "Arthroscopic knee surgery", "6500.00", 1),
]

# provider, name, provider type
PROVIDERS = [
    ("P01", "Riverside Family Medicine", "primary_care"),
    ("P02", "Bayview Imaging Center", "imaging_center"),
    ("P03", "Mercy General Hospital", "hospital"),
    ("P04", "Summit Orthopedics", "specialist"),
    ("P05", "Northgate Labs", "laboratory"),
    ("P06", "Harbor Physical Therapy", "therapy"),
    ("P07", "CityCare Telehealth", "telehealth"),
    ("P08", "Lakeside Infusion Center", "infusion_center"),
    ("P09", "Westside Internal Medicine", "primary_care"),
    ("P10", "Cascade Dermatology", "specialist"),
]

# member, name, date of birth, coverage tier, family ID (None for individual coverage)
MEMBERS = [
    ("M1001", "Maria Alvarez", "1984-07-12", "family", "F01"),
    ("M1013", "Luis Alvarez", "1982-11-03", "family", "F01"),
    ("M1014", "Sofia Alvarez", "2015-05-21", "family", "F01"),
    ("M1002", "Ben Okafor", "1991-03-03", "individual", None),
    ("M1003", "Chen Li", "1976-11-29", "individual", None),
    ("M1004", "Dana Whitfield", "1988-05-17", "family", "F03"),
    ("M1015", "Marcus Whitfield", "1986-02-09", "family", "F03"),
    ("M1005", "Evan Brooks", "1969-09-08", "individual", None),
    ("M1006", "Priya Raman", "1986-08-20", "family", "F04"),
    ("M1008", "Tom Becker", "1979-10-30", "family", "F04"),
    ("M1007", "Gloria Mendez", "1961-04-02", "individual", None),
    ("M1009", "Chen Li", "1990-02-14", "individual", None),
    ("M1010", "Aisha Karim", "1983-01-25", "family", "F05"),
    ("M1016", "Omar Karim", "1980-09-14", "family", "F05"),
    ("M1017", "Yusuf Karim", "2012-03-30", "family", "F05"),
    ("M1011", "Robert Hale", "1958-06-11", "individual", None),
    ("M1012", "Lena Novak", "1995-12-03", "individual", None),
]

# Claims adjudicated before today. Every line was approved; amounts follow the manual.
# claim, member, provider, service date, submitted,
#   [(service code, billed, deductible, copay, coinsurance, plan pays), ...]
HISTORY = [
    ("CLM-4001", "M1001", "P05", "2026-01-10", "2026-01-15", [("LAB-PANEL", "140.00", "85.00", "0.00", "0.00", "0.00")]),
    ("CLM-4002", "M1002", "P01", "2026-01-14", "2026-01-20", [("OV-EST", "150.00", "0.00", "30.00", "0.00", "90.00")]),
    ("CLM-4003", "M1005", "P03", "2026-01-28", "2026-02-09", [("ER-VISIT", "3100.00", "1000.00", "0.00", "90.00", "360.00")]),
    ("CLM-4004", "M1003", "P02", "2026-02-14", "2026-02-20", [("CT-ABD", "1600.00", "900.00", "0.00", "0.00", "0.00")]),
    ("CLM-4005", "M1005", "P02", "2026-02-20", "2026-02-27", [("XRAY-CHEST", "200.00", "0.00", "0.00", "28.00", "112.00")]),
    ("CLM-4006", "M1006", "P09", "2026-01-15", "2026-01-22", [("PV-ANNUAL", "260.00", "0.00", "0.00", "0.00", "220.00")]),
    ("CLM-4007", "M1011", "P03", "2026-01-20", "2026-01-30", [("ER-VISIT", "2900.00", "1000.00", "0.00", "90.00", "360.00")]),
    ("CLM-4008", "M1011", "P04", "2026-03-05", "2026-03-16", [("SURG-ARTHRO", "11200.00", "0.00", "0.00", "1300.00", "5200.00")]),
]
# Tom Becker's ten physical therapy visits so far this year.
_PT_DATES = ["01-06", "01-13", "01-20", "01-27", "02-03", "02-10", "02-17", "02-24", "03-03", "03-10"]
_PT_SUBMITTED = ["01-12", "01-19", "01-26", "02-02", "02-09", "02-16", "02-23", "03-02", "03-09", "03-16"]
for _i, (_dos, _sub) in enumerate(zip(_PT_DATES, _PT_SUBMITTED)):
    _amounts = ("110.00", "0.00", "0.00", "0.00") if _i < 9 else ("10.00", "0.00", "20.00", "80.00")
    HISTORY.append((f"CLM-{4009 + _i}", "M1008", "P06", f"2026-{_dos}", f"2026-{_sub}", [("PT-SESSION", "175.00", *_amounts)]))
HISTORY += [
    ("CLM-4019", "M1016", "P03", "2026-01-12", "2026-01-20", [("ER-VISIT", "2400.00", "1000.00", "0.00", "90.00", "360.00")]),
    ("CLM-4020", "M1015", "P03", "2026-01-25", "2026-02-02", [("ER-VISIT", "2600.00", "1000.00", "0.00", "90.00", "360.00")]),
]

# Pending claims written for specific scenarios.
# claim, member, provider, service date, submitted, [(service code, billed), ...]
PENDING = [
    ("CLM-5001", "M1002", "P01", "2026-02-11", "2026-02-25", [("PV-ANNUAL", "310.00"), ("OV-EST", "150.00")]),
    ("CLM-5003", "M1004", "P02", "2026-02-20", "2026-03-02", [("XRAY-CHEST", "300.00")]),
    ("CLM-5004", "M1003", "P02", "2026-02-14", "2026-03-10", [("CT-ABD", "1600.00")]),
    ("CLM-5005", "M1002", "P02", "2026-03-08", "2026-03-15", [("XRAY-CHEST", "95.00")]),
    ("CLM-5006", "M1001", "P03", "2026-03-02", "2026-03-20", [("ER-VISIT", "2900.00")]),
    ("CLM-5007", "M1003", "P02", "2026-03-15", "2026-03-29", [("MRI-KNEE", "2400.00")]),
    ("CLM-5008", "M1004", "P01", "2026-04-01", "2026-04-03", [("OV-NEW", "260.00")]),
    ("CLM-5009", "M1002", "P07", "2026-04-12", "2026-04-13", [("OV-TELE", "40.00")]),
    ("CLM-5010", "M1003", "P04", "2026-04-02", "2026-04-20", [("SURG-ARTHRO", "11800.00")]),
    ("CLM-5011", "M1004", "P03", "2026-01-05", "2026-05-02", [("ER-VISIT", "2700.00"), ("LAB-PANEL", "160.00")]),
    ("CLM-5012", "M1003", "P04", "2026-04-02", "2026-05-11", [("SURG-ARTHRO", "11800.00")]),
    ("CLM-5013", "M1005", "P05", "2026-05-05", "2026-05-12", [("LAB-PANEL", "120.00")]),
    ("CLM-5014", "M1001", "P02", "2026-05-20", "2026-06-02", [("CT-ABD", "1750.00")]),
    ("CLM-5015", "M1001", "P08", "2026-06-05", "2026-06-09", [("INFUSION", "4100.00")]),
    ("CLM-5016", "M1004", "P06", "2026-03-12", "2026-06-10", [("PT-SESSION", "200.00")]),
    ("CLM-5017", "M1001", "P04", "2026-04-15", "2026-06-20", [("SURG-ARTHRO", "11800.00")]),
    ("CLM-5018", "M1001", "P01", "2026-06-25", "2026-06-26", [("OV-EST", "150.00")]),
    ("CLM-5019", "M1005", "P03", "2026-01-28", "2026-04-20", [("ER-VISIT", "800.00")]),
    ("CLM-5020", "M1004", "P02", "2026-04-06", "2026-04-14", [("MRI-KNEE", "2100.00")]),
    ("CLM-5021", "M1004", "P01", "2026-04-01", "2026-04-28", [("OV-EST", "180.00")]),
    ("CLM-5022", "M1002", "P02", "2026-05-18", "2026-05-26", [("CT-ABD", "1400.00")]),
    ("CLM-5023", "M1005", "P01", "2026-06-14", "2026-06-16", [("OV-EST", "150.00")]),
    ("CLM-5024", "M1001", "P08", "2026-06-19", "2026-06-24", [("INFUSION", "4100.00")]),
    ("CLM-5025", "M1001", "P08", "2026-07-03", "2026-07-08", [("INFUSION", "4100.00")]),
    ("CLM-5026", "M1012", "P07", "2026-02-09", "2026-02-10", [("OV-TELE", "45.00")]),
    ("CLM-5027", "M1007", "P10", "2026-02-17", "2026-02-24", [("OV-NEW", "240.00")]),
    ("CLM-5028", "M1007", "P01", "2026-03-03", "2026-03-09", [("PV-ANNUAL", "280.00")]),
    ("CLM-5029", "M1007", "P02", "2026-03-03", "2026-03-11", [("PV-MAMMO", "290.00")]),
    ("CLM-5030", "M1012", "P05", "2026-03-16", "2026-03-20", [("LAB-PANEL", "110.00")]),
    ("CLM-5031", "M1001", "P02", "2026-03-20", "2026-03-27", [("PV-MAMMO", "300.00")]),
    ("CLM-5032", "M1003", "P01", "2026-04-02", "2026-04-09", [("OV-EST", "140.00")]),
    ("CLM-5033", "M1008", "P06", "2026-04-07", "2026-04-13", [("PT-SESSION", "175.00")]),
    ("CLM-5034", "M1008", "P06", "2026-04-14", "2026-04-20", [("PT-SESSION", "175.00")]),
    ("CLM-5035", "M1001", "P04", "2026-04-15", "2026-04-24", [("OV-EST", "150.00")]),
    ("CLM-5036", "M1008", "P06", "2026-04-21", "2026-04-27", [("PT-SESSION", "175.00")]),
    ("CLM-5037", "M1012", "P01", "2026-04-20", "2026-04-27", [("PV-ANNUAL", "240.00"), ("OV-NEW", "200.00")]),
    ("CLM-5039", "M1010", "P10", "2026-05-06", "2026-05-11", [("OV-NEW", "230.00")]),
    ("CLM-5040", "M1010", "P04", "2026-05-06", "2026-05-13", [("OV-EST", "160.00"), ("INJ-JOINT", "320.00")]),
    ("CLM-5042", "M1007", "P05", "2026-05-12", "2026-05-15", [("LAB-PANEL", "130.00")]),
    ("CLM-5043", "M1007", "P01", "2026-05-12", "2026-05-18", [("OV-EST", "150.00")]),
    ("CLM-5044", "M1004", "P02", "2026-05-19", "2026-05-26", [("PV-MAMMO", "280.00")]),
    ("CLM-5045", "M1011", "P04", "2026-06-09", "2026-06-18", [("SURG-ARTHRO", "11200.00"), ("OV-EST", "165.00")]),
    ("CLM-5047", "M1010", "P02", "2026-06-16", "2026-06-22", [("PV-MAMMO", "240.00")]),
    ("CLM-5048", "M1011", "P02", "2026-06-23", "2026-06-29", [("MRI-KNEE", "2300.00")]),
    ("CLM-5049", "M1006", "P09", "2026-06-30", "2026-07-06", [("PV-ANNUAL", "260.00")]),
    ("CLM-5050", "M1004", "P06", "2026-07-09", "2026-07-14", [("PT-SESSION", "160.00")]),
    ("CLM-5051", "M1008", "P06", "2026-04-02", "2026-07-15", [("PT-SESSION", "175.00")]),
    ("CLM-5052", "M1011", "P02", "2026-07-14", "2026-07-20", [("MRI-KNEE", "2300.00")]),
    ("CLM-5053", "M1009", "P01", "2026-07-20", "2026-07-24", [("OV-EST", "150.00")]),
    ("CLM-5054", "M1007", "P09", "2026-07-28", "2026-08-03", [("PV-ANNUAL", "260.00")]),
    ("CLM-5055", "M1009", "P02", "2026-08-04", "2026-08-10", [("CT-ABD", "1500.00")]),
    ("CLM-5056", "M1006", "P02", "2026-08-12", "2026-08-14", [("PV-MAMMO", "310.00")]),
    ("CLM-5057", "M1006", "P09", "2026-08-12", "2026-08-14", [("OV-EST", "135.00")]),
    ("CLM-5058", "M1003", "P02", "2026-08-11", "2026-08-17", [("CT-ABD", "1650.00")]),
    ("CLM-5059", "M1012", "P03", "2026-05-14", "2026-05-20", [("CT-ABD", "1700.00")]),
    ("CLM-5060", "M1008", "P04", "2026-05-19", "2026-05-21", [("OV-EST", "150.00", "25")]),
    ("CLM-5061", "M1008", "P04", "2026-05-19", "2026-06-02", [("INJ-JOINT", "300.00")]),
    ("CLM-5062", "M1006", "P04", "2026-06-02", "2026-06-04", [("OV-NEW", "220.00")]),
    ("CLM-5063", "M1007", "P02", "2026-07-08", "2026-07-13", [("CT-ABD", "1550.00")]),
    ("CLM-5064", "M1006", "P04", "2026-06-02", "2026-09-04", [("INJ-JOINT", "300.00")]),
    ("CLM-5065", "M1014", "P05", "2026-01-19", "2026-01-26", [("LAB-PANEL", "120.00")]),
    ("CLM-5066", "M1013", "P03", "2026-02-21", "2026-03-01", [("ER-VISIT", "3000.00"), ("XRAY-CHEST", "260.00"), ("LAB-PANEL", "150.00")]),
    ("CLM-5067", "M1014", "P02", "2026-03-25", "2026-03-30", [("XRAY-CHEST", "180.00")]),
    ("CLM-5068", "M1017", "P03", "2026-06-20", "2026-06-29", [("ER-VISIT", "2500.00"), ("XRAY-CHEST", "240.00")]),
    ("CLM-5069", "M1015", "P01", "2026-06-03", "2026-06-08", [("OV-EST", "140.00"), ("LAB-PANEL", "110.00")]),
    # Surgeon's visits around procedures (global surgical package, manual section 4).
    ("CLM-5070", "M1003", "P04", "2026-03-20", "2026-03-26", [("OV-EST", "175.00")]),
    ("CLM-5071", "M1003", "P04", "2026-04-01", "2026-04-06", [("OV-EST", "175.00", "57")]),
    ("CLM-5072", "M1003", "P04", "2026-04-16", "2026-04-22", [("OV-EST", "150.00")]),
    ("CLM-5073", "M1011", "P04", "2026-03-19", "2026-03-25", [("OV-EST", "165.00")]),
    ("CLM-5074", "M1011", "P04", "2026-06-03", "2026-06-08", [("OV-EST", "165.00")]),
    ("CLM-5075", "M1011", "P04", "2026-06-16", "2026-06-22", [("OV-EST", "165.00")]),
    ("CLM-5076", "M1001", "P04", "2026-05-06", "2026-05-12", [("OV-EST", "150.00", "25")]),
    ("CLM-5077", "M1010", "P04", "2026-05-20", "2026-05-26", [("OV-EST", "160.00")]),
    ("CLM-5078", "M1001", "P04", "2026-04-14", "2026-04-17", [("OV-EST", "150.00")]),
]

# Corrected claims: a provider re-submits a claim to replace an earlier one.
CORRECTIONS = {
    "CLM-5019": "CLM-4003",  # ER visit re-billed at a lower amount (replaces a history claim)
    "CLM-5021": "CLM-5008",  # new-patient visit re-billed as established (replaces a pending claim)
}


def _routine_claims() -> list:
    """Routine claims from the day's electronic intake: office visits, labs, X-rays,
    telehealth. Generated with a fixed seed so the queue is the same on every build."""
    rng = random.Random(20260718)
    allowed = {code: float(amt) for code, _, _, amt, _ in FEE_SCHEDULE}
    patterns = [
        ("P01", ["OV-EST"]), ("P01", ["OV-EST", "LAB-PANEL"]), ("P01", ["OV-NEW"]),
        ("P09", ["OV-EST"]), ("P09", ["OV-NEW", "LAB-PANEL"]), ("P10", ["OV-EST"]),
        ("P10", ["OV-NEW"]), ("P05", ["LAB-PANEL"]), ("P02", ["XRAY-CHEST"]), ("P07", ["OV-TELE"]),
    ]
    members = [m[0] for m in MEMBERS]
    # Routine claims are always dated after the last history claim of the member's
    # coverage (the member, or the whole family), so history never needs reordering.
    group = {m[0]: m[4] or m[0] for m in MEMBERS}
    last_history = {}
    for _, mem, _, dos, _, _ in HISTORY:
        last_history[group[mem]] = max(last_history.get(group[mem], ""), dos)
    out = []
    for _ in range(60):
        member = rng.choice(members)
        provider, codes = rng.choice(patterns)
        earliest = date.fromisoformat(last_history.get(group[member], "2026-01-04")) + timedelta(days=1)
        dos = earliest + timedelta(days=rng.randrange(0, (date(2026, 8, 21) - earliest).days))
        lag = rng.randrange(2, 46) if rng.random() > 0.06 else rng.randrange(91, 121)
        lines = []
        for code in codes:
            factor = rng.uniform(0.85, 1.8)
            lines.append((code, f"{round(allowed[code] * factor / 5) * 5:.2f}"))
        out.append((member, provider, dos.isoformat(), (dos + timedelta(days=lag)).isoformat(), lines))
    out.sort(key=lambda c: (c[3], c[0]))
    return [(f"CLM-{6001 + i}", *c) for i, c in enumerate(out)]


PENDING += _routine_claims()


def _established_patients() -> None:
    """A provider bills a new-patient visit only for a patient it has not seen before.
    Routine claims for a patient the provider has already seen this year are billed as
    established-patient visits instead."""
    seen = set()
    for i, (cid, mem, prov, dos, sub, lines) in sorted(
            enumerate(PENDING), key=lambda x: (x[1][3], x[1][4], x[1][0])):
        if cid.startswith("CLM-6") and (mem, prov) in seen:
            PENDING[i] = (cid, mem, prov, dos, sub, [
                ("OV-EST", f"{round(float(b) * 120 / 180 / 5) * 5:.2f}") if c == "OV-NEW" else (c, b, *m)
                for c, b, *m in lines])
        seen.add((mem, prov))


_established_patients()

SCHEMA = """
CREATE TABLE plan (
    plan_id TEXT PRIMARY KEY, name TEXT, plan_year INTEGER,
    deductible TEXT, family_deductible TEXT, oop_max TEXT, family_oop_max TEXT,
    timely_filing_days INTEGER
);
CREATE TABLE fee_schedule (
    service_code TEXT PRIMARY KEY, cpt_code TEXT, description TEXT,
    allowed_amount TEXT, prior_auth_required INTEGER
);
CREATE TABLE providers (provider_id TEXT PRIMARY KEY, name TEXT, provider_type TEXT, in_network INTEGER);
CREATE TABLE members (
    member_id TEXT PRIMARY KEY, name TEXT, date_of_birth TEXT, plan_id TEXT,
    coverage_tier TEXT,      -- individual | family
    family_id TEXT           -- shared by members on the same family coverage
);
CREATE TABLE claims (
    claim_id TEXT PRIMARY KEY, member_id TEXT, provider_id TEXT,
    service_date TEXT, submitted_date TEXT,
    claim_type TEXT,         -- original | corrected
    replaces TEXT,           -- for corrected claims: the claim ID it replaces
    status TEXT              -- active | void
);
CREATE TABLE claim_lines (
    claim_id TEXT, line_no INTEGER, service_code TEXT,
    modifier TEXT,           -- CPT modifier billed with the line (e.g. 25, 57), if any
    billed_amount TEXT,
    status TEXT,             -- pending | approved | denied | void
    denial_reason TEXT,
    deductible TEXT, copay TEXT, coinsurance TEXT, plan_pays TEXT, member_owes TEXT,
    adjudication_seq INTEGER, -- order in which decisions were recorded (0 = before this queue)
    PRIMARY KEY (claim_id, line_no)
);
CREATE TABLE accumulators (
    member_id TEXT, plan_year INTEGER, deductible_met TEXT, oop_spent TEXT,
    PRIMARY KEY (member_id, plan_year)
);
CREATE TABLE family_accumulators (
    family_id TEXT, plan_year INTEGER, deductible_met TEXT, oop_spent TEXT,
    PRIMARY KEY (family_id, plan_year)
);
"""


def cents(v: str) -> int:
    return int(round(float(v) * 100))


def money(c: int) -> str:
    return f"{c / 100:.2f}"


def build(path: Path) -> None:
    if path.exists():
        path.unlink()
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    con.execute("INSERT INTO plan VALUES (?,?,?,?,?,?,?,?)", tuple(PLAN.values()))
    con.executemany("INSERT INTO fee_schedule VALUES (?,?,?,?,?)", FEE_SCHEDULE)
    con.executemany("INSERT INTO providers VALUES (?,?,?,1)", PROVIDERS)
    con.executemany(
        "INSERT INTO members VALUES (?,?,?,?,?,?)",
        [(m, n, dob, PLAN["plan_id"], tier, fam) for m, n, dob, tier, fam in MEMBERS],
    )
    family_of = {m[0]: m[4] for m in MEMBERS}
    acc = {m[0]: [0, 0] for m in MEMBERS}
    fam_acc = {m[4]: [0, 0] for m in MEMBERS if m[4]}

    for cid, mem, prov, dos, sub, lines in HISTORY:
        con.execute("INSERT INTO claims VALUES (?,?,?,?,?,'original',NULL,'active')", (cid, mem, prov, dos, sub))
        for n, (code, billed, ded, copay, coins, plan_pays) in enumerate(lines, start=1):
            owes = cents(ded) + cents(copay) + cents(coins)
            con.execute(
                "INSERT INTO claim_lines VALUES (?,?,?,NULL,?,'approved',NULL,?,?,?,?,?,0)",
                (cid, n, code, billed, ded, copay, coins, plan_pays, money(owes)),
            )
            for bucket in [acc[mem]] + ([fam_acc[family_of[mem]]] if family_of[mem] else []):
                bucket[0] += cents(ded)
                bucket[1] += owes

    for cid, mem, prov, dos, sub, lines in PENDING:
        con.execute(
            "INSERT INTO claims VALUES (?,?,?,?,?,?,?,'active')",
            (cid, mem, prov, dos, sub, "corrected" if cid in CORRECTIONS else "original", CORRECTIONS.get(cid)),
        )
        for n, (code, billed, *modifier) in enumerate(lines, start=1):
            con.execute(
                "INSERT INTO claim_lines VALUES (?,?,?,?,?,'pending',NULL,NULL,NULL,NULL,NULL,NULL,NULL)",
                (cid, n, code, modifier[0] if modifier else None, billed),
            )

    year = PLAN["plan_year"]
    con.executemany("INSERT INTO accumulators VALUES (?,?,?,?)", [(m, year, money(d), money(o)) for m, (d, o) in acc.items()])
    con.executemany("INSERT INTO family_accumulators VALUES (?,?,?,?)", [(f, year, money(d), money(o)) for f, (d, o) in fam_acc.items()])
    con.commit()
    con.close()


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else "claims.db"))
