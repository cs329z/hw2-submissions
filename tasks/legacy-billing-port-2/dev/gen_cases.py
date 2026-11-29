#!/usr/bin/env python3
"""Generate meter-read records for the legacy-billing-port task.

Every record lies inside the input domain documented in instruction.md. About
half are "typical" bills; the rest are steered toward rule boundaries (season
and tariff changes, tier thresholds, demand cut-offs, late-fee steps, tiny
bills) so that the hidden test set exercises every rule many times.

    python gen_cases.py --seed 329 --n 3000 > cases.csv
"""

import argparse
import random
from datetime import date, timedelta

FIRST_DAY = date(2019, 1, 1)
LAST_DAY = date(2026, 12, 31)
MAX_DAYS = 95
MAX_KWH = 9_999_999
MAX_KW = 99_999
MAX_PAST_DUE = 99_999_999

# Dates where the tariff version or the season changes.
BOUNDARIES = [date(2021, 7, 1), date(2024, 3, 1)]
for year in range(2019, 2027):
    BOUNDARIES += [date(year, 6, 1), date(year, 10, 1)]
BOUNDARIES += [date(2020, 2, 29), date(2024, 2, 29), date(2020, 1, 1), date(2025, 1, 1)]


def log_uniform(rng: random.Random, lo: float, hi: float) -> float:
    return lo * (hi / lo) ** rng.random()


def pick_period(rng: random.Random) -> tuple[date, date]:
    roll = rng.random()
    if roll < 0.55:
        days = rng.randint(26, 34)
    elif roll < 0.70:
        days = rng.randint(1, 5)
    else:
        days = rng.randint(1, MAX_DAYS)

    if rng.random() < 0.45:
        # Place the period on or across a boundary.
        boundary = rng.choice(BOUNDARIES)
        start = boundary - timedelta(days=rng.randint(0, days))
    else:
        start = FIRST_DAY + timedelta(days=rng.randrange((LAST_DAY - FIRST_DAY).days))
    start = max(start, FIRST_DAY)
    end = min(start + timedelta(days=days), LAST_DAY)
    if end <= start:
        start = end - timedelta(days=1)
    return start, end


def pick_usage(rng: random.Random, cls: str, days: int) -> tuple[int, int]:
    roll = rng.random()
    if roll < 0.05:
        total = 0
    elif roll < 0.12:
        total = rng.randint(0, 12)
    elif cls == "RES":
        if roll < 0.45:
            # Near a multiple of a plausible per-day baseline allowance.
            per_day = rng.choice([11, 14, 17, 20])
            total = days * per_day * rng.choice([1, 4]) + rng.randint(-6, 6)
        else:
            total = round(days * log_uniform(rng, 0.5, 400))
    elif cls == "COM":
        total = round(days * log_uniform(rng, 5, 60000))
    else:
        if roll < 0.45:
            total = days * 400 + rng.randint(-8, 8)
        else:
            total = round(days * log_uniform(rng, 40, 200000))
    total = max(0, min(total, 2 * MAX_KWH))

    roll = rng.random()
    if roll < 0.08:
        peak = 0
    elif roll < 0.16:
        peak = total
    else:
        peak = round(total * rng.random())
    peak = min(peak, MAX_KWH)
    offpeak = min(total - peak, MAX_KWH)
    return peak, offpeak


def pick_demand(rng: random.Random, cls: str) -> int:
    roll = rng.random()
    if cls == "RES":
        return 0 if roll < 0.7 else rng.randint(0, 30)
    if cls == "COM":
        return rng.randint(17, 23) if roll < 0.3 else round(log_uniform(rng, 1, 8000))
    return rng.randint(46, 54) if roll < 0.3 else round(log_uniform(rng, 1, MAX_KW))


def pick_arrears(rng: random.Random) -> tuple[int, int]:
    roll = rng.random()
    if roll < 0.5:
        past_due = 0
    elif roll < 0.56:
        past_due = 5000
    elif roll < 0.62:
        past_due = rng.randint(4985, 5015)
    else:
        past_due = round(log_uniform(rng, 1, MAX_PAST_DUE))

    roll = rng.random()
    if roll < 0.25:
        days_late = 0
    elif roll < 0.6:
        days_late = rng.choice([5, 30, 60, 90, 120]) + rng.randint(-2, 2)
    else:
        days_late = rng.randint(0, 120)
    return past_due, max(0, min(days_late, 120))


def pick_flags(rng: random.Random) -> str:
    flags = [f for f in "ALMEP" if rng.random() < 0.3]
    rng.shuffle(flags)
    return "".join(flags) or "-"


def make_record(rng: random.Random) -> str:
    account = "".join(rng.choice("ABCDEFGHJKLMNPRSTUVWXYZ") for _ in range(2))
    account += f"{rng.randrange(10**6):06d}"
    cls = rng.choice(["RES", "COM", "IND"])
    start, end = pick_period(rng)
    peak, offpeak = pick_usage(rng, cls, (end - start).days)
    demand = pick_demand(rng, cls)
    past_due, days_late = pick_arrears(rng)
    flags = pick_flags(rng)
    if rng.random() < 0.04:
        # A tiny residential bill, where flat credits can exceed the charges.
        cls = "RES"
        start, end = pick_period(rng)
        end = start + timedelta(days=rng.randint(1, 3))
        peak, offpeak = rng.randint(0, 2), rng.randint(0, 2)
        if "P" not in flags and rng.random() < 0.8:
            flags = (flags.strip("-") + "P")
    return (
        f"{account},{cls},{start.isoformat()},{end.isoformat()},"
        f"{peak},{offpeak},{demand},{past_due},{days_late},{flags}"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--n", type=int, required=True)
    args = parser.parse_args()
    rng = random.Random(args.seed)
    for _ in range(args.n):
        print(make_record(rng))


if __name__ == "__main__":
    main()
