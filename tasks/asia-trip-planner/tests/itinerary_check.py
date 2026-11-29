"""Checks an itinerary against the trip requirements in instruction.md.

Written independently of the reference solver: it takes the tickets as
resolved by the flight service and reports every violated requirement.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

TRIP_START = date(2026, 12, 14)
TRIP_END = date(2027, 1, 9)
MUST_VISIT = {"TYO", "SEL"}
CONNECTION_MAX = timedelta(hours=6)
SAME_TICKET_MIN = timedelta(minutes=60)
SEPARATE_TICKET_MIN = timedelta(minutes=180)
MAX_LEG_FLIGHTS = 3


def check(tickets: list[dict], asia: set[str]) -> tuple[list[str], int]:
    """`tickets` are offers as returned by GET /offers/{id}: each has a
    `price` and `flights`, every flight with `flight_id`, `operated_by`,
    `origin`, `destination`, `departure`, `arrival` (ISO 8601 with offset).
    Returns (violations, total cost)."""
    errors = []
    flights = []
    for t, ticket in enumerate(tickets):
        for f in ticket["flights"]:
            flights.append({
                **f,
                "ticket": t,
                "dep": datetime.fromisoformat(f["departure"]),
                "arr": datetime.fromisoformat(f["arrival"]),
            })
    total = sum(t["price"] for t in tickets)
    if not flights:
        return ["itinerary has no flights"], total

    flights.sort(key=lambda f: f["dep"])
    physical = [f["operated_by"] for f in flights]
    if len(set(physical)) != len(physical):
        errors.append("the same physical flight is booked more than once")

    # Each ticket's flights must be flown in the order the ticket lists them.
    for ticket in tickets:
        ids = [f["flight_id"] for f in ticket["flights"]]
        flown = [f["flight_id"] for f in flights if f["flight_id"] in ids]
        if flown != ids:
            errors.append(f"ticket flights {ids} are not flown in order")

    first, last = flights[0], flights[-1]
    if first["origin"] != "SFO":
        errors.append("trip does not start at SFO")
    if last["destination"] != "SFO":
        errors.append("trip does not end at SFO")
    if first["dep"].date() < TRIP_START:
        errors.append(f"first flight departs {first['dep'].date()}, before {TRIP_START}")
    if last["arr"].date() > TRIP_END:
        errors.append(f"last flight arrives {last['arr'].date()}, after {TRIP_END}")

    stays = []
    leg_flights = 1  # flights since the last stay (or since leaving SFO)
    for a, b in zip(flights, flights[1:]):
        if a["destination"] != b["origin"]:
            errors.append(f"{a['flight_id']} lands at {a['destination']} but "
                          f"{b['flight_id']} departs {b['origin']}")
            continue
        here = a["destination"]
        gap = b["dep"] - a["arr"]
        if here == "SFO":
            errors.append("trip passes through SFO mid-trip")
        if gap <= CONNECTION_MAX:
            minimum = SAME_TICKET_MIN if a["ticket"] == b["ticket"] else SEPARATE_TICKET_MIN
            if gap < minimum:
                errors.append(f"connection at {here} is {gap}, under {minimum}")
            leg_flights += 1
            if leg_flights == MAX_LEG_FLIGHTS + 1:
                errors.append(f"more than {MAX_LEG_FLIGHTS} flights between stops "
                              f"(reaching {b['destination']})")
            continue
        leg_flights = 1
        nights = (b["dep"].date() - a["arr"].date()).days
        stays.append(here)
        if here not in asia:
            errors.append(f"stay in {here}, which is not in Asia")
        if not 3 <= nights <= 6:
            errors.append(f"stay in {here} is {nights} nights, not 3-6")

    if len(set(stays)) != len(stays):
        errors.append(f"a city is stayed in more than once: {stays}")
    if not 4 <= len(stays) <= 5:
        errors.append(f"trip has {len(stays)} stays, not 4 or 5")
    if not MUST_VISIT & set(stays):
        errors.append("trip does not stay in TYO or SEL")
    return errors, total
