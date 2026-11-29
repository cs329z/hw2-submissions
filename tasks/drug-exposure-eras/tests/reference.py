"""Reference drug-era computation in plain Python.

This is written independently of the oracle's SQL (solution/solve.sh) so the
two implementations cross-check each other. The verifier uses this module to
produce the expected output on hidden databases. It follows instruction.md
literally: clean the records, then walk each patient-ingredient's timeline one
calendar day at a time.
"""

import sqlite3
from collections import defaultdict
from datetime import date, timedelta

MIN_GRACE_DAYS = 30
STOCKPILE_CAP = 90


def grace_window(last_fill_day_supply: int) -> int:
    """Rule 8: max(30, half of the supply dispensed on the era's latest fill day, rounded down)."""
    return max(MIN_GRACE_DAYS, last_fill_day_supply // 2)


def compute_eras(db_path: str) -> set[tuple]:
    con = sqlite3.connect(db_path)
    mapping = defaultdict(set)
    for product, ingredient in con.execute("SELECT product_name, ingredient FROM product_ingredients"):
        mapping[product.strip().lower()].add(ingredient)

    # Rules 1-4: drop invalid supply, normalize names and dates, collapse duplicates.
    records = set()
    for pid, product, fill_date, supply, rx, status in con.execute(
        "SELECT patient_id, product_name, fill_date, days_supply, rx_number, claim_status FROM drug_fills"
    ):
        if supply is None or supply <= 0:
            continue
        records.add((pid, product.strip().lower(), fill_date.strip()[:10], supply, rx, status))

    # Rule 5: a reversal cancels the paid fill with the same patient, rx number, date and supply.
    reversed_keys = {(pid, rx, day, supply) for pid, _, day, supply, rx, status in records if status == "REVERSED"}
    fills = [
        (pid, product, day, supply)
        for pid, product, day, supply, rx, status in records
        if status == "PAID" and (pid, rx, day, supply) not in reversed_keys
    ]

    # Rule 9: expand inpatient stays into a set of days per patient.
    inpatient = defaultdict(set)
    for pid, admit, discharge in con.execute("SELECT patient_id, admit_date, discharge_date FROM inpatient_stays"):
        day, last = date.fromisoformat(admit), date.fromisoformat(discharge)
        while day <= last:
            inpatient[pid].add(day)
            day += timedelta(days=1)
    con.close()

    # Rules 6-7: map products to ingredients (combination products map to several),
    # summing the supply dispensed per patient, ingredient and day.
    dispensed = defaultdict(lambda: defaultdict(int))
    for pid, product, day, supply in fills:
        for ingredient in mapping.get(product, ()):
            dispensed[(pid, ingredient)][date.fromisoformat(day)] += supply

    eras = set()
    for (pid, ingredient), by_day in dispensed.items():
        eras |= _walk(pid, ingredient, by_day, inpatient[pid])
    return eras


def _walk(pid, ingredient, by_day, inpatient_days):
    """Rule 8: walk forward one day at a time with a running supply on hand."""
    eras = set()
    last_fill = max(by_day)
    day = min(by_day)
    on_hand = 0
    uncovered_run = 0  # uncovered days since supply last ran out
    last_added = 0  # supply dispensed on the most recent fill day
    era = None
    while day <= last_fill or on_hand > 0:
        added = by_day.get(day, 0)
        if added:
            if era is not None and on_hand == 0 and uncovered_run > grace_window(last_added):
                eras.add(_row(pid, ingredient, era))
                era = None
            if era is None:
                era = {"start": day, "end": None, "supply": 0, "gap": 0}
            else:
                era["gap"] += uncovered_run
            uncovered_run = 0
            on_hand = min(on_hand + added, STOCKPILE_CAP)  # excess over the cap is discarded
            last_added = added
            era["supply"] += added
        if day in inpatient_days:
            pass  # supply paused; day is neither covered nor uncovered
        elif on_hand > 0:
            on_hand -= 1
            era["end"] = day
        else:
            uncovered_run += 1
        day += timedelta(days=1)
    eras.add(_row(pid, ingredient, era))
    return eras


def _row(pid, ingredient, era):
    return (pid, ingredient, era["start"].isoformat(), era["end"].isoformat(), era["supply"], era["gap"])
