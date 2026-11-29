#!/usr/bin/env python3
"""Reference Python port of the legacy billcalc binary (oracle solution).

Reads meter-read records on stdin and writes one bill summary per line.

The legacy engine computes in single-precision floats, with a few expressions
promoted to double. Python floats are doubles, so every single-precision
operation is done in double and then rounded to the nearest float with f32().
That is exact for one +, -, * or / at a time, which is why each operation
below is wrapped separately and in the legacy order.
"""

import math
import struct
import sys
from datetime import date, timedelta

SUMMER, WINTER = 0, 1
TARIFF_STARTS = [date(2021, 7, 1), date(2024, 3, 1)]


def f32(x: float) -> float:
    """Round a double to the nearest single-precision float."""
    return struct.unpack("f", struct.pack("f", x))[0]


def table(values):
    """Store a nested table of decimal constants as single-precision floats."""
    if isinstance(values, list):
        return [table(v) for v in values]
    return f32(values)


# Dollars per kWh: ENERGY[class][version][season][tier]
ENERGY = {
    "RES": table([
        [[0.21480, 0.27350, 0.34120], [0.19870, 0.25140, 0.31060]],
        [[0.23915, 0.30480, 0.38260], [0.22140, 0.28035, 0.34710]],
        [[0.27630, 0.35215, 0.44190], [0.25480, 0.32370, 0.40125]],
    ]),
    "COM": table([
        [[0.18940, 0, 0], [0.16720, 0, 0]],
        [[0.20875, 0, 0], [0.18410, 0, 0]],
        [[0.24360, 0, 0], [0.21590, 0, 0]],
    ]),
    "IND": table([
        [[0.13250, 0.11480, 0], [0.12110, 0.10390, 0]],
        [[0.14620, 0.12730, 0], [0.13360, 0.11540, 0]],
        [[0.16980, 0.14850, 0], [0.15540, 0.13420, 0]],
    ]),
}
# Dollars per peak kWh: PEAK_ADDER[class][version][season]
PEAK_ADDER = {
    "RES": table([[0.065, 0.012], [0.074, 0.015], [0.091, 0.019]]),
    "COM": table([[0.052, 0.009], [0.061, 0.011], [0.073, 0.014]]),
    "IND": table([[0.039, 0.0], [0.045, 0.0], [0.056, 0.0]]),
}
EV_CREDIT = table([0.035, 0.040, 0.050])  # dollars per off-peak kWh, by version
EV_DAILY = f32(0.16438)  # extra dollars per day on the EV plan
DAILY = {  # dollars per day, by version
    "RES": table([0.32877, 0.36164, 0.49315]),
    "COM": table([0.82192, 0.90411, 0.98630]),
    "IND": table([4.93151, 5.42466, 6.08219]),
}
# Dollars per kW per 30 days: DEMAND[class][version][season]
DEMAND = {
    "RES": table([[0, 0], [0, 0], [0, 0]]),
    "COM": table([[14.25, 9.85], [15.80, 10.90], [18.15, 12.55]]),
    "IND": table([[18.90, 13.20], [20.75, 14.50], [23.90, 16.70]]),
}
BASELINE = [14, 11]  # RES kWh per day, by season
MEDICAL_EXTRA = 6
IND_BLOCK_PER_DAY = 400
TAX_RATE = {"RES": f32(0.075), "COM": f32(0.0625), "IND": f32(0.0875)}

LOW_INCOME_RATE = f32(0.30)
AUTOPAY_RATE = f32(0.015)
LATE_RATE = f32(0.015)


def round2(x: float) -> float:
    """Legacy rounding to cents: done in double, stored back as a float."""
    return f32(math.floor(x * 100.0 + 0.5) / 100.0)


def version_of(day: date) -> int:
    return sum(day >= start for start in TARIFF_STARTS)


def season_of(day: date) -> int:
    return SUMMER if 6 <= day.month <= 9 else WINTER


def segments(start: date, end: date) -> list[tuple[int, int, int]]:
    """Split [start, end) into runs of (days, version, season)."""
    runs: list[list[int]] = []
    day = start
    while day < end:
        key = (version_of(day), season_of(day))
        if runs and (runs[-1][1], runs[-1][2]) == key:
            runs[-1][0] += 1
        else:
            runs.append([1, *key])
        day += timedelta(days=1)
    return [tuple(run) for run in runs]


def bill(line: str) -> str:
    account, cls, start_s, end_s, peak_s, off_s, kw_s, due_s, late_s, flags = line.split(",")
    start, end = date.fromisoformat(start_s), date.fromisoformat(end_s)
    days = (end - start).days
    peak, offpeak, demand_kw = int(peak_s), int(off_s), int(kw_s)
    past_due_cents, days_late = int(due_s), int(late_s)

    autopay = "A" in flags
    paperless = "P" in flags
    low_income = cls == "RES" and "L" in flags
    medical = cls == "RES" and "M" in flags
    ev = cls == "RES" and "E" in flags

    billed_kw = 0
    if cls == "COM":
        billed_kw = demand_kw if demand_kw >= 20 else 0
    elif cls == "IND":
        billed_kw = max(demand_kw, 50)

    energy = tou = fixed = demand = 0.0
    for d, v, s in segments(start, end):
        # Usage is prorated by days, in fractional kWh.
        p = f32(f32(peak * d) / days)
        o = f32(f32(offpeak * d) / days)
        kwh = f32(p + o)

        t1, t2, t3 = kwh, 0.0, 0.0
        if cls == "RES":
            allow = float(d * (BASELINE[s] + (MEDICAL_EXTRA if medical else 0)))
            t1 = min(kwh, allow)
            t2 = min(f32(kwh - t1), f32(3 * allow))
            t3 = f32(f32(kwh - t1) - t2)
        elif cls == "IND":
            t1 = min(kwh, float(d * IND_BLOCK_PER_DAY))
            t2 = f32(kwh - t1)
        rate = ENERGY[cls][v][s]
        seg_energy = f32(f32(f32(t1 * rate[0]) + f32(t2 * rate[1])) + f32(t3 * rate[2]))
        energy = f32(energy + seg_energy)

        tou = f32(tou + f32(p * PEAK_ADDER[cls][v][s]))
        if ev:
            tou = f32(tou - f32(o * EV_CREDIT[v]))

        daily = f32(DAILY[cls][v] + (EV_DAILY if ev else 0.0))
        fixed = f32(fixed + f32(d * daily))
        # The legacy code divides by a double literal here, so this term is
        # computed in double before being added back into the float total.
        demand = f32(demand + f32(f32(billed_kw * DEMAND[cls][v][s]) * d) / 30.0)

    charges = f32(f32(f32(energy + tou) + fixed) + demand)

    discount = 0.0
    if low_income:
        discount = f32(discount + f32(LOW_INCOME_RATE * f32(f32(energy + tou) + fixed)))
    if autopay and past_due_cents == 0:
        a = min(f32(AUTOPAY_RATE * f32(charges - discount)), 7.5)
        discount = f32(discount + a)
    if paperless:
        # The paperless credit cannot push a bill below zero.
        credit = min(f32(0.75), f32(charges - discount))
        discount = f32(discount + credit)
    charges = round2(f32(charges - discount))

    tax = round2(f32(charges * TAX_RATE[cls]))

    # The integer is converted to a float (and may lose its low digits) first.
    past_due = f32(f32(past_due_cents) / 100.0)
    late = 0.0
    if past_due_cents > 0 and days_late > 5 and not low_income:
        months = (days_late + 29) // 30
        late = f32(f32(past_due * LATE_RATE) * months)
        if past_due_cents >= 5000 and late < 5.0:
            late = 5.0
        late = round2(late)

    due = f32(f32(f32(charges + tax) + late) + past_due)
    return f"{account} days={days} charges={charges:.2f} tax={tax:.2f} late={late:.2f} due={due:.2f}"


def main() -> None:
    for raw in sys.stdin:
        line = raw.strip()
        if line:
            print(bill(line))


if __name__ == "__main__":
    main()
