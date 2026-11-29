#!/usr/bin/env python3
"""Check that the hidden test set rejects plausible-but-wrong ports.

Each mutant is the oracle with one rule replaced by a natural mistake (the kind
of simplification an agent makes after too little probing). For every mutant we
count how many hidden records it gets wrong; a count of 0 would mean the test
set does not exercise that rule.

    python dev/mutation_check.py
"""

import subprocess
import sys
import tempfile
from pathlib import Path

TASK = Path(__file__).resolve().parent.parent
ORACLE = (TASK / "solution" / "billcalc.py").read_text()
CASES = (TASK / "tests" / "cases.csv").read_text()
EXPECTED = (TASK / "tests" / "expected.txt").read_text().splitlines()

# name -> (text in the oracle, replacement)
MUTANTS = {
    "all arithmetic in double precision": (
        '    return struct.unpack("f", struct.pack("f", x))[0]',
        "    return x",
    ),
    "demand term kept in single precision": (
        "demand = f32(demand + f32(f32(billed_kw * DEMAND[cls][v][s]) * d) / 30.0)",
        "demand = f32(demand + f32(f32(f32(billed_kw * DEMAND[cls][v][s]) * d) / f32(30.0)))",
    ),
    "cent rounding done in single precision": (
        "return f32(math.floor(x * 100.0 + 0.5) / 100.0)",
        "return f32(math.floor(f32(f32(x * 100.0) + 0.5)) / 100.0)",
    ),
    "cent rounding half to even": (
        "return f32(math.floor(x * 100.0 + 0.5) / 100.0)",
        "return f32(round(x * 100.0) / 100.0)",
    ),
    "usage prorated as days/total first": (
        "p = f32(f32(peak * d) / days)",
        "p = f32(peak * f32(d / days))",
    ),
    "usage prorated to whole kWh": (
        "kwh = f32(p + o)",
        "p, o = float(int(p)), float(int(o)); kwh = f32(p + o)",
    ),
    "segment energy added tier by tier": (
        "energy = f32(energy + seg_energy)",
        "energy = f32(f32(f32(energy + f32(t1 * rate[0])) + f32(t2 * rate[1])) + f32(t3 * rate[2]))",
    ),
    "charges summed in a different order": (
        "charges = f32(f32(f32(energy + tou) + fixed) + demand)",
        "charges = f32(f32(energy + tou) + f32(fixed + demand))",
    ),
    "amount due summed in a different order": (
        "due = f32(f32(f32(charges + tax) + late) + past_due)",
        "due = f32(f32(charges + tax) + f32(late + past_due))",
    ),
    "amount due summed exactly in cents": (
        "due = f32(f32(f32(charges + tax) + late) + past_due)",
        "due = (round(charges * 100) + round(tax * 100) + round(late * 100) + past_due_cents) / 100",
    ),
    "tier allowance ignores the season": (
        "allow = float(d * (BASELINE[s] +",
        "allow = float(d * (BASELINE[0] +",
    ),
    "tier 2 is 3x baseline wide, mistaken as 4x": (
        "t2 = min(f32(kwh - t1), f32(3 * allow))",
        "t2 = min(f32(kwh - t1), f32(4 * allow))",
    ),
    "medical baseline ignored": (
        "(MEDICAL_EXTRA if medical else 0)",
        "0",
    ),
    "EV flag applied to every class": (
        'ev = cls == "RES" and "E" in flags',
        'ev = "E" in flags',
    ),
    "low-income flag applied to every class": (
        'low_income = cls == "RES" and "L" in flags',
        'low_income = "L" in flags',
    ),
    "EV daily surcharge missing": (
        "(EV_DAILY if ev else 0.0)",
        "0.0",
    ),
    "tariff change date off by one day": (
        "TARIFF_STARTS = [date(2021, 7, 1), date(2024, 3, 1)]",
        "TARIFF_STARTS = [date(2021, 7, 2), date(2024, 3, 1)]",
    ),
    "second tariff revision missed": (
        "TARIFF_STARTS = [date(2021, 7, 1), date(2024, 3, 1)]",
        "TARIFF_STARTS = [date(2021, 7, 1), date(2030, 1, 1)]",
    ),
    "summer ends one month early": (
        "return SUMMER if 6 <= day.month <= 9 else WINTER",
        "return SUMMER if 6 <= day.month <= 8 else WINTER",
    ),
    "COM demand threshold exclusive": (
        "billed_kw = demand_kw if demand_kw >= 20 else 0",
        "billed_kw = demand_kw if demand_kw > 20 else 0",
    ),
    "COM demand threshold missing": (
        "billed_kw = demand_kw if demand_kw >= 20 else 0",
        "billed_kw = demand_kw",
    ),
    "IND minimum billed demand missing": (
        "billed_kw = max(demand_kw, 50)",
        "billed_kw = demand_kw",
    ),
    "IND block size slightly off": (
        "IND_BLOCK_PER_DAY = 400",
        "IND_BLOCK_PER_DAY = 401",
    ),
    "low-income discount applied after rounding": (
        "discount = f32(discount + f32(LOW_INCOME_RATE * f32(f32(energy + tou) + fixed)))",
        "discount = f32(discount + round2(f32(LOW_INCOME_RATE * f32(f32(energy + tou) + fixed))))",
    ),
    "autopay discount has no cap": (
        "a = min(f32(AUTOPAY_RATE * f32(charges - discount)), 7.5)",
        "a = f32(AUTOPAY_RATE * f32(charges - discount))",
    ),
    "autopay discount ignores the low-income discount": (
        "a = min(f32(AUTOPAY_RATE * f32(charges - discount)), 7.5)",
        "a = min(f32(AUTOPAY_RATE * charges), 7.5)",
    ),
    "autopay kept despite a past-due balance": (
        "if autopay and past_due_cents == 0:",
        "if autopay:",
    ),
    "paperless credit not clamped": (
        "credit = min(f32(0.75), f32(charges - discount))",
        "credit = f32(0.75)",
    ),
    "late-fee grace period off by one": (
        "if past_due_cents > 0 and days_late > 5 and not low_income:",
        "if past_due_cents > 0 and days_late >= 5 and not low_income:",
    ),
    "no late-fee grace period": (
        "if past_due_cents > 0 and days_late > 5 and not low_income:",
        "if past_due_cents > 0 and days_late > 0 and not low_income:",
    ),
    "low-income customers charged late fees": (
        "if past_due_cents > 0 and days_late > 5 and not low_income:",
        "if past_due_cents > 0 and days_late > 5:",
    ),
    "late-fee months rounded down": (
        "months = (days_late + 29) // 30",
        "months = max(1, days_late // 30)",
    ),
    "late-fee minimum threshold exclusive": (
        "if past_due_cents >= 5000 and late < 5.0:",
        "if past_due_cents > 5000 and late < 5.0:",
    ),
    "late-fee minimum missing": (
        "if past_due_cents >= 5000 and late < 5.0:",
        "if False:",
    ),
    "late fee multiplies rate by months first": (
        "late = f32(f32(past_due * LATE_RATE) * months)",
        "late = f32(past_due * f32(LATE_RATE * months))",
    ),
}


def mismatches(source: str) -> int:
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as handle:
        handle.write(source)
    proc = subprocess.run(
        [sys.executable, handle.name], input=CASES, capture_output=True, text=True
    )
    Path(handle.name).unlink()
    output = proc.stdout.splitlines()
    wrong = sum(1 for want, got in zip(EXPECTED, output) if want != got)
    return wrong + abs(len(EXPECTED) - len(output))


def main() -> int:
    assert mismatches(ORACLE) == 0, "the oracle itself does not match expected.txt"
    print(f"oracle: 0/{len(EXPECTED)} wrong")
    weakest = len(EXPECTED)
    for name, (old, new) in MUTANTS.items():
        assert ORACLE.count(old) == 1, f"mutation target not unique: {name}"
        wrong = mismatches(ORACLE.replace(old, new))
        weakest = min(weakest, wrong)
        print(f"{wrong:5d} wrong  {name}")
    print(f"weakest mutant is caught by {weakest} records")
    return 0 if weakest > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
