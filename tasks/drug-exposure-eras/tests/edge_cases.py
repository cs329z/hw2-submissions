"""Hand-built edge cases with hand-computed expected eras.

Each patient isolates one rule from instruction.md. The expected rows were
worked out by hand (not by reference.py), so this also guards against a bug
in the reference implementation.
"""

import sqlite3

from generate_data import PRODUCT_INGREDIENTS, write_db

MET = "Metformin Hydrochloride 500 MG Oral Tablet"
ATOR = "Atorvastatin 20 MG Oral Tablet"
LIPITOR = "Lipitor 20 MG Oral Tablet"
LISI = "Lisinopril 10 MG Oral Tablet"
LISI_HCTZ = "Lisinopril 20 MG / Hydrochlorothiazide 12.5 MG Oral Tablet"
HCTZ = "Hydrochlorothiazide 25 MG Oral Tablet"
AMLO = "Amlodipine 5 MG Oral Tablet"
SERT = "Sertraline 50 MG Oral Tablet"
LEVO = "Levothyroxine 0.05 MG Oral Tablet"

# (patient_id, product_name, fill_date, days_supply[, rx_number, claim_status])
# rx_number defaults to one per patient and product, and claim_status to PAID.
FILLS = [
    # 101: early refill stacks, then an 18-day gap within the window.
    (101, MET, "2025-01-01", 30),
    (101, MET, "2025-01-25", 30),
    (101, MET, "2025-03-20", 30),
    # 102: exactly 30 uncovered days (leap February) still merges.
    (102, LISI, "2024-01-01", 30),
    (102, LISI, "2024-03-01", 30),
    # 103: 31 uncovered days starts a new era.
    (103, LISI, "2023-01-01", 30),
    (103, LISI, "2023-03-03", 30),
    # 104: the same fill sent twice with different casing, spacing and a timestamp.
    (104, ATOR, "2024-05-01", 90),
    (104, "  ATORVASTATIN 20 MG ORAL TABLET ", "2024-05-01 13:45:00", 90),
    # 105: two different products of one ingredient on the same day both count and stack.
    (105, LIPITOR, "2024-02-10", 30),
    (105, ATOR, "2024-02-10", 30),
    # 106: a combination product counts toward both ingredients.
    (106, LISI_HCTZ, "2024-06-01", 30),
    (106, HCTZ, "2024-06-15", 30),
    # 107: only invalid or unmapped fills, so no eras.
    (107, SERT, "2023-04-01", None),
    (107, SERT, "2023-05-01", 0),
    (107, "Cholecalciferol 1000 UNT Oral Capsule", "2023-05-01", 30),
    # 108: an invalid fill in the middle is ignored.
    (108, SERT, "2023-07-01", 30),
    (108, SERT, "2023-07-20", 0),
    (108, SERT, "2023-08-05", 30),
    # 109: an early 90-day refill hits the 90-day cap; a long gap then starts a fresh era.
    (109, LEVO, "2023-01-01", 90),
    (109, LEVO, "2023-02-01", 90),
    (109, LEVO, "2023-09-01", 30),
    # 110: exact duplicate rows (different fill_id), inserted out of order.
    (110, AMLO, "2024-03-01", 30),
    (110, AMLO, "2024-03-01", 30),
    # 111: same product, same day, different supply are two fills; crosses a year.
    (111, MET, "2023-12-15", 60),
    (111, MET, "2023-12-15", 30),
    # 112: a reversal cancels only the fill with the same rx number, date and supply,
    # even though the rx number is shared with other refills.
    (112, SERT, "2024-01-01", 30, "RX112A", "PAID"),
    (112, SERT, "2024-01-31", 30, "RX112A", "PAID"),
    (112, " SERTRALINE 50 MG ORAL TABLET", "2024-01-31 18:00:00", 30, "RX112A", "REVERSED"),
    (112, SERT, "2024-03-01", 30, "RX112A", "PAID"),
    # 113: reversed and re-billed the same day with a different supply.
    (113, LEVO, "2023-05-01", 90, "RX113A", "PAID"),
    (113, LEVO, "2023-05-01 09:12:00", 90, "RX113A", "REVERSED"),
    (113, LEVO, "2023-05-01 09:15:00", 30, "RX113A", "PAID"),
    # 114: a reversal whose supply matches no paid fill cancels nothing.
    (114, AMLO, "2024-08-01", 30, "RX114A", "PAID"),
    (114, AMLO, "2024-08-01", 60, "RX114A", "REVERSED"),
    # 115: an inpatient stay in the middle of a supply pauses it.
    (115, MET, "2024-04-01", 30),
    # 116: inpatient days inside a gap are not uncovered days.
    (116, LISI, "2023-01-01", 30),
    (116, LISI, "2023-03-10", 30),
    # 117: overlapping stay records; a fill dispensed during the stay.
    (117, ATOR, "2024-09-01", 30),
    (117, ATOR, "2024-09-27", 30),
    # 118: a stay after supply runs out does not extend the era.
    (118, SERT, "2025-02-01", 30),
    # 119: the first fill is dispensed while inpatient.
    (119, HCTZ, "2023-06-10", 7),
    # 120: the only fill has a product name with different case and extra spaces.
    (120, "  lipitor 20 mg ORAL tablet ", "2024-01-05", 30),
    # 121: a negative-supply adjustment record is ignored.
    (121, AMLO, "2024-01-01", 30),
    (121, AMLO, "2024-01-10", -30),
    (121, AMLO, "2024-02-15", 30),
    # 122: an early 90-day refill would exceed the 90-day cap; the excess is discarded.
    (122, MET, "2024-01-01", 90),
    (122, MET, "2024-02-15", 90),
    # 123: after a 90-day fill the grace window is 45 days, so a 44-day gap joins.
    (123, LISI, "2023-01-01", 90),
    (123, LISI, "2023-05-15", 30),
    # 124: ...and a 46-day gap after a 90-day fill starts a new era.
    (124, SERT, "2023-01-01", 90),
    (124, SERT, "2023-05-17", 30),
    # 125: the grace window comes from the most recent fill day, not the largest fill.
    (125, ATOR, "2024-01-01", 90),
    (125, ATOR, "2024-04-05", 30),
    (125, ATOR, "2024-06-12", 30),
    # 126: same-day fills are summed for the grace window (before the cap).
    (126, AMLO, "2023-03-01", 60),
    (126, "Norvasc 5 MG Oral Tablet", "2023-03-01", 60),
    (126, AMLO, "2023-07-25", 30),
    # 127: an odd same-day total (90 + 7 = 97) gives a grace window of 48 (rounded down),
    # so a 49-day gap starts a new era.
    (127, MET, "2023-01-01", 90),
    (127, "Glucophage 500 MG Oral Tablet", "2023-01-01", 7),
    (127, MET, "2023-05-20", 30),
]

# (patient_id, admit_date, discharge_date)
STAYS = [
    (115, "2024-04-10", "2024-04-14"),
    (116, "2023-02-10", "2023-02-19"),
    (117, "2024-09-20", "2024-09-25"),
    (117, "2024-09-25", "2024-09-27"),
    (118, "2025-01-10", "2025-01-12"),
    (118, "2025-03-03", "2025-03-05"),
    (119, "2023-06-08", "2023-06-11"),
]

EXPECTED = {
    (101, "metformin", "2025-01-01", "2025-04-18", 90, 18),
    (102, "lisinopril", "2024-01-01", "2024-03-30", 60, 30),
    (103, "lisinopril", "2023-01-01", "2023-01-30", 30, 0),
    (103, "lisinopril", "2023-03-03", "2023-04-01", 30, 0),
    (104, "atorvastatin", "2024-05-01", "2024-07-29", 90, 0),
    (105, "atorvastatin", "2024-02-10", "2024-04-09", 60, 0),
    (106, "lisinopril", "2024-06-01", "2024-06-30", 30, 0),
    (106, "hydrochlorothiazide", "2024-06-01", "2024-07-30", 60, 0),
    (108, "sertraline", "2023-07-01", "2023-09-03", 60, 5),
    (109, "levothyroxine", "2023-01-01", "2023-05-01", 180, 0),
    (109, "levothyroxine", "2023-09-01", "2023-09-30", 30, 0),
    (110, "amlodipine", "2024-03-01", "2024-03-30", 30, 0),
    (111, "metformin", "2023-12-15", "2024-03-13", 90, 0),
    (112, "sertraline", "2024-01-01", "2024-03-30", 60, 30),
    (113, "levothyroxine", "2023-05-01", "2023-05-30", 30, 0),
    (114, "amlodipine", "2024-08-01", "2024-08-30", 30, 0),
    (115, "metformin", "2024-04-01", "2024-05-05", 30, 0),
    (116, "lisinopril", "2023-01-01", "2023-04-08", 60, 28),
    (117, "atorvastatin", "2024-09-01", "2024-11-07", 60, 0),
    (118, "sertraline", "2025-02-01", "2025-03-02", 30, 0),
    (119, "hydrochlorothiazide", "2023-06-10", "2023-06-18", 7, 0),
    (120, "atorvastatin", "2024-01-05", "2024-02-03", 30, 0),
    (121, "amlodipine", "2024-01-01", "2024-03-15", 60, 15),
    (122, "metformin", "2024-01-01", "2024-05-14", 180, 0),
    (123, "lisinopril", "2023-01-01", "2023-06-13", 120, 44),
    (124, "sertraline", "2023-01-01", "2023-03-31", 90, 0),
    (124, "sertraline", "2023-05-17", "2023-06-15", 30, 0),
    (125, "atorvastatin", "2024-01-01", "2024-05-04", 120, 5),
    (125, "atorvastatin", "2024-06-12", "2024-07-11", 30, 0),
    (126, "amlodipine", "2023-03-01", "2023-08-23", 150, 56),
    (127, "metformin", "2023-01-01", "2023-03-31", 97, 0),
    (127, "metformin", "2023-05-20", "2023-06-18", 30, 0),
}


def build(path: str) -> None:
    rows = []
    for fill in reversed(FILLS):  # out of order on purpose
        pid, name, day, supply, *rest = fill
        rx, status = rest if rest else (f"RX{pid}-{name.strip().lower()}", "PAID")
        rows.append([pid, name, day, supply, supply, rx, status])
    write_db(path, rows, list(STAYS), first_id=5000)
