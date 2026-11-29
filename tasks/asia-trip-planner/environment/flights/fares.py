"""Deterministic fare data for the asia-trip-planner flight service.

Everything here is a pure function of SEED: the flight schedule, every
listing's fare, and the price of every bundled offer. The flight service and
the reference solver both import this module, so they always agree.
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

SEED = "asia-trip-planner-v1"

FIRST_DATE = date(2026, 12, 12)
LAST_DATE = date(2027, 1, 10)

# code: (name, region, lat, lon, utc_offset_hours)
AIRPORTS = {
    "SFO": ("San Francisco", "North America", 37.62, -122.38, -8),
    "LAX": ("Los Angeles", "North America", 33.94, -118.41, -8),
    "SEA": ("Seattle", "North America", 47.45, -122.31, -8),
    "YVR": ("Vancouver", "North America", 49.19, -123.18, -8),
    "HNL": ("Honolulu", "Oceania", 21.32, -157.92, -10),
    "SYD": ("Sydney", "Oceania", -33.95, 151.18, 11),
    "AKL": ("Auckland", "Oceania", -37.01, 174.79, 13),
    "TYO": ("Tokyo", "Asia", 35.55, 139.78, 9),
    "OSA": ("Osaka", "Asia", 34.43, 135.23, 9),
    "SEL": ("Seoul", "Asia", 37.46, 126.44, 9),
    "PUS": ("Busan", "Asia", 35.18, 128.94, 9),
    "TPE": ("Taipei", "Asia", 25.08, 121.23, 8),
    "HKG": ("Hong Kong", "Asia", 22.31, 113.91, 8),
    "MNL": ("Manila", "Asia", 14.51, 121.02, 8),
    "CEB": ("Cebu", "Asia", 10.31, 123.98, 8),
    "SIN": ("Singapore", "Asia", 1.36, 103.99, 8),
    "KUL": ("Kuala Lumpur", "Asia", 2.74, 101.70, 8),
    "PEN": ("Penang", "Asia", 5.30, 100.28, 8),
    "DPS": ("Bali", "Asia", -8.75, 115.17, 8),
    "CGK": ("Jakarta", "Asia", -6.13, 106.66, 7),
    "BKK": ("Bangkok", "Asia", 13.69, 100.75, 7),
    "CNX": ("Chiang Mai", "Asia", 18.77, 98.96, 7),
    "HKT": ("Phuket", "Asia", 8.11, 98.31, 7),
    "HAN": ("Hanoi", "Asia", 21.22, 105.81, 7),
    "SGN": ("Ho Chi Minh City", "Asia", 10.82, 106.66, 7),
    "DAD": ("Da Nang", "Asia", 16.04, 108.20, 7),
    "PNH": ("Phnom Penh", "Asia", 11.55, 104.84, 7),
    "REP": ("Siem Reap", "Asia", 13.41, 103.81, 7),
    "LPQ": ("Luang Prabang", "Asia", 19.90, 102.16, 7),
}

# code: (name, kind, alliance or None)
CARRIERS = {
    "PW": ("Pacifica Airways", "full-service", "Horizon"),
    "KS": ("Kestrel Air", "full-service", "Horizon"),
    "MO": ("Monsoon Airlines", "full-service", "Meridian"),
    "LR": ("Lotus Regional", "regional", "Meridian"),
    "JP": ("JetPeak", "low-cost", None),
}

# Undirected routes; each is flown in both directions.
ROUTES = {
    "PW": "SFO-TYO SFO-SEL SFO-HKG SFO-TPE SFO-HNL SFO-LAX SFO-SEA SFO-YVR "
          "SFO-SYD SFO-AKL LAX-TYO LAX-HNL LAX-SYD SEA-TYO SEA-SEL HNL-TYO",
    "KS": "TYO-SFO SEL-SFO TYO-YVR TYO-HNL TYO-SEL TYO-OSA TYO-TPE TYO-HKG "
          "TYO-BKK TYO-SIN TYO-MNL TYO-HAN TYO-SGN TYO-DPS TYO-SYD SEL-PUS "
          "SEL-OSA SEL-TPE SEL-HKG SEL-BKK SEL-SIN SEL-DAD SEL-CEB",
    "MO": "SIN-SFO HKG-SFO HKG-YVR SIN-SYD SIN-BKK SIN-HKG SIN-KUL SIN-PEN "
          "SIN-DPS SIN-CGK SIN-MNL SIN-SGN SIN-HAN SIN-HKT SIN-TPE BKK-HKG "
          "BKK-HKT BKK-CNX BKK-SGN BKK-HAN BKK-DPS BKK-TPE BKK-OSA HKG-TPE "
          "HKG-MNL HKG-SGN HKG-DPS HKG-OSA",
    "LR": "BKK-CNX BKK-PNH BKK-REP BKK-LPQ BKK-HKT BKK-DAD HAN-SGN HAN-DAD "
          "HAN-LPQ HAN-REP SGN-PNH SGN-DAD SGN-REP CNX-LPQ",
    "JP": "KUL-SIN KUL-PEN KUL-BKK KUL-HKT KUL-DPS KUL-CGK KUL-SGN KUL-HAN "
          "KUL-MNL KUL-HKG KUL-TPE KUL-OSA KUL-SEL KUL-SYD MNL-CEB MNL-OSA "
          "MNL-TYO MNL-SEL MNL-TPE MNL-HKG MNL-SIN CEB-SEL CEB-OSA OSA-TPE "
          "OSA-SEL OSA-HNL TYO-HNL SEL-HNL DPS-SYD",
}

NORTH_AMERICA = {c for c, a in AIRPORTS.items() if a[1] == "North America"}


def _unit(*parts) -> float:
    """Deterministic pseudo-random number in [0, 1) keyed by parts."""
    h = hashlib.sha256("|".join(map(str, (SEED,) + parts)).encode()).digest()
    return int.from_bytes(h[:8], "big") / 2**64


def _jitter(width: float, *parts) -> float:
    """Multiplicative noise in [1 - width, 1 + width]."""
    return 1 + width * (2 * _unit(*parts) - 1)


def distance_km(a: str, b: str) -> float:
    _, _, lat1, lon1, _ = AIRPORTS[a]
    _, _, lat2, lon2, _ = AIRPORTS[b]
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def tz(code: str) -> timezone:
    return timezone(timedelta(hours=AIRPORTS[code][4]))


@dataclass(frozen=True)
class Listing:
    """One flight number on one date, as sold by its marketing carrier."""

    idx: int
    flight_id: str  # e.g. "KS0412-20261218"
    carrier: str
    origin: str
    dest: str
    depart: datetime  # aware, origin local time
    arrive: datetime  # aware, destination local time
    operated_by: str  # flight_id of the operating flight (itself if not a codeshare)
    fare: int

    @property
    def alliance(self) -> str | None:
        return CARRIERS[self.carrier][2]


def _season(origin: str, dest: str, day: date) -> float:
    """Holiday demand multiplier for a departure on `day` (origin local date)."""
    m, d = day.month, day.day
    outbound = origin in NORTH_AMERICA and dest not in NORTH_AMERICA
    inbound = dest in NORTH_AMERICA and origin not in NORTH_AMERICA
    if outbound:
        if m == 12 and 18 <= d <= 24:
            return 1.40
        if m == 12 and d >= 25:
            return 1.10
    elif inbound:
        if m == 1 and d <= 5:
            return 1.40
        if m == 12 and d >= 26:
            return 1.15
    elif (m == 12 and d >= 23) or (m == 1 and d <= 2):
        return 1.20
    return 1.0


def _base_fare(carrier: str, origin: str, dest: str) -> float:
    kind = CARRIERS[carrier][1]
    km = distance_km(origin, dest)
    if kind == "low-cost":
        fare = 25 + 0.055 * km
    elif kind == "regional":
        fare = 45 + 0.12 * km
    else:
        fare = 60 + 0.11 * km
    # Short-haul within North America is cheap on the US carrier.
    if origin in NORTH_AMERICA and dest in NORTH_AMERICA | {"HNL"} or (
        dest in NORTH_AMERICA and origin == "HNL"
    ):
        fare *= 0.6
    return fare


def _block_minutes(origin: str, dest: str) -> int:
    return int(40 + distance_km(origin, dest) / 13.5)  # ~810 km/h plus taxi


def _flight_number(used: set, lo: int, span: int, *key) -> int:
    """A deterministic flight number in [lo, lo + span) not already in `used`."""
    n = lo + int(_unit("num", *key) * span)
    while n in used:
        n = lo + (n - lo + 1) % span
    used.add(n)
    return n


def build_listings() -> list[Listing]:
    """Every marketed flight from FIRST_DATE through LAST_DATE."""
    used_numbers: dict[str, set] = {c: set() for c in CARRIERS}
    codeshare_numbers: dict[tuple, int] = {}
    operating: list[tuple] = []
    for carrier, routes in ROUTES.items():
        for route in routes.split():
            a, b = route.split("-")
            for origin, dest in ((a, b), (b, a)):
                key = (carrier, origin, dest)
                # 1 or 2 departures a day; low-cost/regional skip some weekdays.
                per_day = 2 if _unit("freq", *key) < 0.25 else 1
                kind = CARRIERS[carrier][1]
                skip = set()
                if kind != "full-service":
                    skip = {d for d in range(7) if _unit("dow", *key, d) < 0.3}
                times = sorted(
                    360 + int(_unit("time", *key, i) * 1050) // 5 * 5
                    for i in range(per_day)
                )
                for i, minutes in enumerate(times):
                    number = _flight_number(used_numbers[carrier], 100, 900, *key, i)
                    operating.append((carrier, origin, dest, number, minutes, skip))

    listings: list[Listing] = []
    day = FIRST_DATE
    while day <= LAST_DATE:
        for carrier, origin, dest, number, minutes, skip in operating:
            if day.weekday() in skip:
                continue
            depart = datetime(day.year, day.month, day.day, tzinfo=tz(origin)) + timedelta(
                minutes=minutes
            )
            arrive = (depart + timedelta(minutes=_block_minutes(origin, dest))).astimezone(
                tz(dest)
            )
            flight_id = f"{carrier}{number:04d}-{day:%Y%m%d}"
            fare = (
                _base_fare(carrier, origin, dest)
                * _season(origin, dest, day)
                * (1.08 if day.weekday() in (4, 6) else 1.0)
                * _jitter(0.12, "fare", flight_id)
            )
            listings.append(
                Listing(len(listings), flight_id, carrier, origin, dest, depart, arrive,
                        flight_id, round(fare))
            )
            # Alliance partners sell some full-service and regional flights as codeshares.
            alliance = CARRIERS[carrier][2]
            if alliance and _unit("codeshare", carrier, origin, dest, number) < 0.35:
                partner = next(
                    c for c, (_, _, al) in CARRIERS.items() if al == alliance and c != carrier
                )
                if (carrier, number) not in codeshare_numbers:
                    codeshare_numbers[carrier, number] = _flight_number(
                        used_numbers[partner], 5000, 4000, "codeshare", carrier, number
                    )
                cs_number = codeshare_numbers[carrier, number]
                cs_id = f"{partner}{cs_number:04d}-{day:%Y%m%d}"
                cs_fare = fare * (0.88 + 0.30 * _unit("csfare", cs_id))
                listings.append(
                    Listing(len(listings), cs_id, partner, origin, dest, depart, arrive,
                            flight_id, round(cs_fare))
                )
        day += timedelta(days=1)
    return listings


# ---------------------------------------------------------------------------
# Offers (tickets). An offer is a kind plus the listings it covers, in order.
#   one-way      1 listing, or 2 same-alliance listings connecting 60 min - 6 h
#   round-trip   SFO->X then Y->SFO (X may differ from Y: open-jaw), direct
#                flights, same alliance
#   multi-city   A->B then B->C, direct flights, same alliance, leaving B
#                2-7 days after arriving
# ---------------------------------------------------------------------------

MIN_CONNECT = timedelta(minutes=60)
MAX_CONNECT = timedelta(hours=6)


def same_alliance(*ls: Listing) -> bool:
    alliance = ls[0].alliance
    return alliance is not None and all(l.alliance == alliance for l in ls)


def can_connect(a: Listing, b: Listing) -> bool:
    gap = b.depart - a.arrive
    return a.dest == b.origin and MIN_CONNECT <= gap <= MAX_CONNECT


# A bundled ticket is priced like a real fare: the sum of one fare component
# per flight. Each component is the flight's fare times a discount for the
# ticket type, with its own seeded noise, so bundle prices cannot be computed
# from one-way fares alone.
DISCOUNT = {"one-way": 0.88, "round-trip": 0.72, "open-jaw": 0.80, "multi-city": 0.85}


def component(l: Listing, kind: str) -> int:
    """This flight's fare component on a bundled ticket of the given kind."""
    return round(l.fare * DISCOUNT[kind] * _jitter(0.05, kind, l.flight_id))


def offer_price(kind: str, ls: tuple[Listing, ...]) -> int:
    if kind == "one-way" and len(ls) == 1:
        return ls[0].fare
    if kind == "round-trip" and ls[0].dest != ls[1].origin:
        kind = "open-jaw"
    return sum(component(l, kind) for l in ls)


def multi_city_gap_ok(a: Listing, b: Listing) -> bool:
    days = (b.depart.date() - a.arrive.date()).days
    return a.dest == b.origin and 2 <= days <= 7


def one_way_pair_ok(a: Listing, b: Listing) -> bool:
    return same_alliance(a, b) and can_connect(a, b) and b.dest != a.origin


def round_trip_ok(a: Listing, b: Listing) -> bool:
    return (a.origin == "SFO" and b.dest == "SFO" and same_alliance(a, b)
            and b.depart > a.arrive)


def multi_city_ok(a: Listing, b: Listing) -> bool:
    return same_alliance(a, b) and multi_city_gap_ok(a, b)


if __name__ == "__main__":
    from collections import Counter

    listings = build_listings()
    codeshares = sum(l.operated_by != l.flight_id for l in listings)
    print(f"{len(listings)} listings ({codeshares} codeshares)")
    print(Counter(l.carrier for l in listings))
    for l in listings[:5]:
        print(l.flight_id, l.origin, l.dest, l.depart.isoformat(), l.arrive.isoformat(), l.fare)
