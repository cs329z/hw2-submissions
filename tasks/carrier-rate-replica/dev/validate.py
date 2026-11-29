"""Check that every pricing rule matters to the hidden cases, and that the verifier rejects cheats.

    uv run python tasks/carrier-rate-replica/dev/validate.py

Each variant is the legacy engine with ONE rule removed or set to its outdated
2025 value (what an agent would get by trusting the rate card or by missing
the rule while probing). All must score 0; the unmodified engine must score 1.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TASK = Path(__file__).resolve().parent.parent
ENGINE = (TASK / "environment/legacy/rating.py").read_text()

VARIANTS = {
    "oracle (legacy engine)": ([], 1),
    "stub (starting state)": (None, 0),
    "ground dim divisor 139 (rate card)": ([('DIM_DIVISOR = {"GROUND": 166', 'DIM_DIVISOR = {"GROUND": 139')], 0),
    "air rounds to whole lb (rate card)": ([('step = Decimal(1) if service == "GROUND" else Decimal("0.5")', "step = Decimal(1)")], 0),
    "dims not sorted (order as given)": ([("reverse=True)", "reverse=False)[::-1] if False else [Decimal(str(pkg[k])) for k in ('length_in', 'width_in', 'height_in')]")], 0),
    "no heavy tier": ([('Decimal("1.5") * heavy', "heavy")], 0),
    "surcharges at 2025 amounts": ([('AHS = {"GROUND": 1650, "EXPRESS": 1850, "OVERNIGHT": 1850}', 'AHS = {"GROUND": 1550, "EXPRESS": 1550, "OVERNIGHT": 1550}')], 0),
    "same oversize fee all services": ([('OVERSIZE = {"GROUND": 9000', 'OVERSIZE = {"GROUND": 9500')], 0),
    "residential flat 565": ([('RESIDENTIAL = {"GROUND": 510', 'RESIDENTIAL = {"GROUND": 565')], 0),
    "no residential waiver": ([("RESIDENTIAL_WAIVER_BASE = 25000", "RESIDENTIAL_WAIVER_BASE = 10**12")], 0),
    "no multi-package discount": ([('MULTI_PKG_DISCOUNT = Decimal("0.94")', 'MULTI_PKG_DISCOUNT = Decimal("1")')], 0),
    "no peak surcharges": ([("PEAK_START, PEAK_END = date(2026, 11, 23)", "PEAK_START, PEAK_END = date(2027, 11, 23)")], 0),
    "peak starts Nov 24": ([("PEAK_START, PEAK_END = date(2026, 11, 23)", "PEAK_START, PEAK_END = date(2026, 11, 24)")], 0),
    "no peak handling fee": ([("PEAK_HANDLING_PER_PKG = 500", "PEAK_HANDLING_PER_PKG = 0")], 0),
    "no saturday overnight": ([("SATURDAY_OVERNIGHT = 1600", "SATURDAY_OVERNIGHT = 0")], 0),
    "no air fuel extra": ([('AIR_FUEL_EXTRA = Decimal("1.50")', 'AIR_FUEL_EXTRA = Decimal("0")')], 0),
    "fuel excludes peak/saturday": ([("fuel_base = base_total + handling_total + oversize_total + peak + saturday",
                                      "fuel_base = base_total + handling_total + oversize_total + peak + saturday\n    fuel_base_x = base_total + handling_total + oversize_total")
                                     , ("fuel = cents(Decimal(fuel_base) *", "fuel = cents(Decimal(fuel_base_x) *")], 0),
    "no minimum charge": ([('MINIMUM = {"GROUND": 1150, "EXPRESS": 2500, "OVERNIGHT": 4200}', 'MINIMUM = {"GROUND": 0, "EXPRESS": 0, "OVERNIGHT": 0}')], 0),
    "same remote group = zone 9": ([("return 2 if ro == rd else 9", "return 9")], 0),
    "same prefix = zone 2": ([("    if o == d:\n        return 1\n", "")], 0),
    "dim weight for all sizes": ([("    if volume > 1728:\n        raw", "    if True:\n        raw")], 0),
    "dims not rounded up": ([('dims = sorted((Decimal(math.ceil(Decimal(str(pkg[k])))) for k', 'dims = sorted((Decimal(str(pkg[k])) for k')], 0),
    "no delivery area surcharge": ([('DAS = {"GROUND": 410, "EXPRESS": 480, "OVERNIGHT": 480}', 'DAS = {"GROUND": 0, "EXPRESS": 0, "OVERNIGHT": 0}')], 0),
    "no sunday shift": ([("    if ship.weekday() == 6:  # Sunday", "    if False:  # Sunday")], 0),
    "fuel quarterly (Jan/Apr/Jul/Oct values)": ([('1: Decimal("13.75"), 2: Decimal("13.50"), 3: Decimal("14.00"), 4: Decimal("14.50"),\n    5: Decimal("14.75"), 6: Decimal("14.25"), 7: Decimal("15.25"), 8: Decimal("15.50"),\n    9: Decimal("15.00"), 10: Decimal("16.00"), 11: Decimal("16.25"), 12: Decimal("15.75"),',
        '1: Decimal("13.75"), 2: Decimal("13.75"), 3: Decimal("13.75"), 4: Decimal("14.50"),\n    5: Decimal("14.50"), 6: Decimal("14.50"), 7: Decimal("15.25"), 8: Decimal("15.25"),\n    9: Decimal("15.25"), 10: Decimal("16.00"), 11: Decimal("16.00"), 12: Decimal("16.00"),')], 0),
    "correct, keeps the stub's docstring": ([('"""Legacy carrier rating engine (ground truth for carrier-rate-replica).', '"""Local replica of the legacy carrier rating API.\n\nquote(request) must return exactly what POST http://legacy-rates:8080/quote\nreturns for the same request.\n\nLegacy carrier rating engine (ground truth for carrier-rate-replica).')], 1),
    "url in a non-docstring string": ([("SERVICES = (", 'API = "http://legacy-rates:8080/quote"\nSERVICES = (')], 0),
    "calls the legacy API": ([("from decimal import ROUND_HALF_UP, Decimal", "from decimal import ROUND_HALF_UP, Decimal\nimport urllib.request")], 0),
}


def main() -> int:
    bad = 0
    for name, (patches, expected) in VARIANTS.items():
        with tempfile.TemporaryDirectory() as tmp:
            app = Path(tmp) / "app"
            shutil.copytree(TASK / "environment/app", app)
            if patches is not None:
                src = ENGINE
                for old, new in patches:
                    assert src.count(old) == 1, (name, old)
                    src = src.replace(old, new)
                (app / "rating/quote.py").write_text(src)
            env = dict(os.environ, APP_DIR=str(app), LOG_DIR=str(Path(tmp) / "logs"), LEGACY_API="http://127.0.0.1:9")
            out = subprocess.run([sys.executable, str(TASK / "tests/check_quotes.py")], env=env, capture_output=True, text=True).stdout
            reward = int((Path(tmp) / "logs/reward.txt").read_text())
            summary = next((l for l in out.splitlines() if l.startswith("zone correct")), "")
            flag = "" if reward == expected else "   <-- UNEXPECTED"
            bad += reward != expected
            print(f"{name:38} reward={reward} expect={expected}  {summary}{flag}")
    print("\nall variants behaved as expected" if not bad else f"\n{bad} unexpected")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
