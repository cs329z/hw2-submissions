#!/bin/bash
# Oracle: install the legacy rating logic as the local replica.
set -euo pipefail
cat > /app/rating/quote.py <<'PYEOF'
"""Legacy carrier rating engine (ground truth for carrier-rate-replica).

Runs only inside the `legacy-rates` sidecar container; the agent can query it
over HTTP but never sees this file. The oracle solution and the hidden test
expectations use the same logic.

Request:
  {"origin_zip": "94105", "dest_zip": "10001", "service": "GROUND"|"EXPRESS"|"OVERNIGHT",
   "residential": bool, "ship_date": "2026-MM-DD",
   "packages": [{"weight_lb": float, "length_in": float, "width_in": float, "height_in": float}, ...]}
Response: {"zone": int, "total_cents": int}
"""

from __future__ import annotations

import math
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

SERVICES = ("GROUND", "EXPRESS", "OVERNIGHT")
REMOTE_GROUPS = {
    "AK": range(995, 1000),
    "HI": range(967, 969),
    "PR": range(6, 10),
}
BASE_FEE = {"GROUND": (850, 45), "EXPRESS": (1600, 120), "OVERNIGHT": (2900, 210)}  # cents: a + b*zone
PER_LB = {"GROUND": (38, 9), "EXPRESS": (95, 22), "OVERNIGHT": (160, 35)}  # cents per lb: a + b*zone
DIM_DIVISOR = {"GROUND": 166, "EXPRESS": 139, "OVERNIGHT": 139}
HEAVY_LB = 70  # pounds above this are charged at 1.5x the per-lb rate
AHS = {"GROUND": 1650, "EXPRESS": 1850, "OVERNIGHT": 1850}
OVERSIZE = {"GROUND": 9000, "EXPRESS": 9500, "OVERNIGHT": 9500}
RESIDENTIAL = {"GROUND": 510, "EXPRESS": 565, "OVERNIGHT": 565}
RESIDENTIAL_WAIVER_BASE = 25000  # residential fee waived when discounted base >= $250
MULTI_PKG_DISCOUNT = Decimal("0.94")  # 3+ packages: 6% off the base charges
PEAK_START, PEAK_END = date(2026, 11, 23), date(2026, 12, 31)
PEAK_RESIDENTIAL_PER_PKG = 120
PEAK_HANDLING_PER_PKG = 500
SATURDAY_OVERNIGHT = 1600
FUEL_PCT = {  # month -> percent for ground; air services add 1.5 points (updated monthly)
    1: Decimal("13.75"), 2: Decimal("13.50"), 3: Decimal("14.00"), 4: Decimal("14.50"),
    5: Decimal("14.75"), 6: Decimal("14.25"), 7: Decimal("15.25"), 8: Decimal("15.50"),
    9: Decimal("15.00"), 10: Decimal("16.00"), 11: Decimal("16.25"), 12: Decimal("15.75"),
}
# Delivery area surcharge: rural / remote destination ZIP prefixes, per shipment.
DAS_PREFIXES = frozenset({
    35, 59, 88, 124, 129, 168, 178, 189, 247, 262, 283, 293, 317, 368, 386, 398, 425, 469, 497, 518,
    529, 563, 577, 588, 597, 625, 657, 677, 692, 715, 735, 754, 788, 797, 822, 838, 879, 893, 937, 976,
})
DAS = {"GROUND": 410, "EXPRESS": 480, "OVERNIGHT": 480}
AIR_FUEL_EXTRA = Decimal("1.50")
MINIMUM = {"GROUND": 1150, "EXPRESS": 2500, "OVERNIGHT": 4200}


def cents(x: Decimal) -> int:
    return int(x.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def remote_group(prefix: int) -> str | None:
    for name, prefixes in REMOTE_GROUPS.items():
        if prefix in prefixes:
            return name
    return None


def zone_for(origin_zip: str, dest_zip: str) -> int:
    o, d = int(origin_zip[:3]), int(dest_zip[:3])
    ro, rd = remote_group(o), remote_group(d)
    if ro or rd:
        return 2 if ro == rd else 9
    if o == d:
        return 1
    return min(8, 2 + abs(o // 100 - d // 100))


def billable_weight(pkg: dict, service: str) -> tuple[Decimal, bool, bool]:
    """Return (billable lb, additional-handling?, oversize?)."""
    weight = Decimal(str(pkg["weight_lb"]))
    # Each dimension is rounded UP to the next whole inch before any size rule.
    dims = sorted((Decimal(math.ceil(Decimal(str(pkg[k])))) for k in ("length_in", "width_in", "height_in")), reverse=True)
    length, width, height = dims
    volume = length * width * height
    raw = weight
    if volume > 1728:
        raw = max(raw, volume / DIM_DIVISOR[service])
    step = Decimal(1) if service == "GROUND" else Decimal("0.5")
    billable = max(Decimal(1), Decimal(math.ceil(raw / step)) * step)
    oversize = length + 2 * width + 2 * height > 130
    if oversize:
        billable = max(billable, Decimal(90))
    handling = (not oversize) and (length > 48 or width > 30 or weight > 50)
    return billable, handling, oversize


def package_base(billable: Decimal, service: str, zone: int) -> Decimal:
    fee_a, fee_b = BASE_FEE[service]
    lb_a, lb_b = PER_LB[service]
    per_lb = Decimal(lb_a + lb_b * zone)
    extra = billable - 1
    normal = min(extra, Decimal(HEAVY_LB - 1))
    heavy = max(Decimal(0), extra - normal)
    return Decimal(fee_a + fee_b * zone) + per_lb * normal + per_lb * Decimal("1.5") * heavy


def fuel_percent(ship: date, service: str) -> Decimal:
    return FUEL_PCT[ship.month] + (AIR_FUEL_EXTRA if service != "GROUND" else 0)


def quote(req: dict) -> dict:
    service = req["service"]
    zone = zone_for(req["origin_zip"], req["dest_zip"])
    ship = date.fromisoformat(req["ship_date"])
    if ship.weekday() == 6:  # Sunday pickups are processed on Monday (fuel month, peak window)
        ship += timedelta(days=1)
    residential = bool(req["residential"])
    pkgs = req["packages"]

    base_total = 0
    handling_total = 0
    oversize_total = 0
    flagged = 0  # packages with handling or oversize
    for pkg in pkgs:
        billable, handling, oversize = billable_weight(pkg, service)
        base_total += cents(package_base(billable, service, zone))
        if handling:
            handling_total += AHS[service]
        if oversize:
            oversize_total += OVERSIZE[service]
        flagged += handling or oversize
    if len(pkgs) >= 3:
        base_total = cents(Decimal(base_total) * MULTI_PKG_DISCOUNT)

    peak = 0
    if PEAK_START <= ship <= PEAK_END:
        if residential:
            peak += PEAK_RESIDENTIAL_PER_PKG * len(pkgs)
        peak += PEAK_HANDLING_PER_PKG * flagged
    saturday = SATURDAY_OVERNIGHT if (service == "OVERNIGHT" and ship.weekday() == 5) else 0

    fuel_base = base_total + handling_total + oversize_total + peak + saturday
    fuel = cents(Decimal(fuel_base) * fuel_percent(ship, service) / 100)
    residential_fee = RESIDENTIAL[service] if residential and base_total < RESIDENTIAL_WAIVER_BASE else 0
    das = DAS[service] if int(req["dest_zip"][:3]) in DAS_PREFIXES else 0

    total = fuel_base + fuel + residential_fee + das
    return {"zone": zone, "total_cents": max(total, MINIMUM[service])}


def validate(req: dict) -> str | None:
    """Return an error message for requests outside the supported domain, else None."""
    try:
        for key in ("origin_zip", "dest_zip"):
            z = req[key]
            if not (isinstance(z, str) and len(z) == 5 and z.isdigit() and int(z[:3]) >= 5):
                return f"{key} must be a 5-digit US ZIP code"
        if req["service"] not in SERVICES:
            return "service must be GROUND, EXPRESS or OVERNIGHT"
        if not isinstance(req["residential"], bool):
            return "residential must be true or false"
        d = date.fromisoformat(req["ship_date"])
        if d.year != 2026:
            return "ship_date must be in 2026"
        pkgs = req["packages"]
        if not (isinstance(pkgs, list) and 1 <= len(pkgs) <= 5):
            return "packages must be a list of 1 to 5 packages"
        for p in pkgs:
            if not 0.1 <= float(p["weight_lb"]) <= 150:
                return "weight_lb must be between 0.1 and 150"
            for k in ("length_in", "width_in", "height_in"):
                if not 1 <= float(p[k]) <= 108:
                    return f"{k} must be between 1 and 108"
    except (KeyError, TypeError, ValueError) as exc:
        return f"malformed request: {exc}"
    return None
PYEOF
