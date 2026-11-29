"""Checks the reference solver against brute force on small instances.

Run from the repository root:

    uv run python tasks/asia-trip-planner/solution/brute_force_check.py

Each instance restricts the airports, the trip window, and the number of
stays so that every flight sequence can be enumerated. Brute force tries
every sequence and every way of splitting it into tickets; it shares only
the fare data with the solver, not its search logic.
"""

from __future__ import annotations

import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solver  # noqa: E402
from solver import fares  # noqa: E402

INSTANCES = [
    # (Asian cities, other airports, window start, window end, min/max stays)
    ({"TYO", "SEL", "OSA", "MNL"}, {"HNL"}, date(2026, 12, 14), date(2026, 12, 24), (2, 2)),
    ({"TYO", "SEL", "TPE", "HKG"}, {"HNL", "LAX"}, date(2026, 12, 18), date(2026, 12, 29), (2, 2)),
    ({"SEL", "OSA", "CEB", "MNL"}, {"HNL"}, date(2026, 12, 26), date(2027, 1, 9), (2, 3)),
    ({"TYO", "BKK", "CNX", "SIN"}, {"YVR"}, date(2026, 12, 14), date(2026, 12, 27), (2, 3)),
    ({"TYO", "SIN", "KUL", "DPS", "HKG"}, {"SYD"}, date(2026, 12, 20), date(2027, 1, 3), (2, 3)),
]


def restrict(asia, others, start, end, stays):
    """Point the solver at a sub-instance."""
    allowed = asia | others | {"SFO"}
    solver.ASIA = set(asia)
    solver.TRIP_START, solver.TRIP_END = start, end
    solver.MIN_STAYS, solver.MAX_STAYS = stays
    solver.DEPARTURES.clear()
    for l in sorted(solver.LISTINGS, key=lambda l: l.depart):
        if l.origin in allowed and l.dest in allowed:
            solver.DEPARTURES[l.origin].append(l)
    solver.DEPART_TIMES.clear()
    solver.DEPART_TIMES.update({a: [l.depart for l in ls] for a, ls in solver.DEPARTURES.items()})
    solver.hop.cache_clear()
    solver.bound.cache_clear()


def cheapest_tickets(seq, stay_after):
    """Cheapest valid split of a flight sequence into tickets, or None.
    `stay_after[i]` is True when there is a stay between flights i and i+1."""
    n = len(seq)
    best = [None]

    def connection_ok(ticket_of):
        for i in range(n - 1):
            if stay_after[i]:
                continue
            gap = seq[i + 1].depart - seq[i].arrive
            same = ticket_of[i] == ticket_of[i + 1]
            if gap < (solver.SAME_TICKET if same else solver.SEPARATE_TICKETS):
                return False
        return True

    def assign(i, ticket_of, cost, next_id):
        if best[0] is not None and cost >= best[0]:
            return
        while i < n and ticket_of[i] is not None:
            i += 1
        if i == n:
            if connection_ok(ticket_of):
                best[0] = cost
            return
        # One-way, alone.
        ticket_of[i] = next_id
        assign(i + 1, ticket_of, cost + fares.offer_price("one-way", (seq[i],)), next_id + 1)
        # Two-flight tickets pairing flight i with a later one.
        pairs = []
        if i + 1 < n and not stay_after[i] and fares.one_way_pair_ok(seq[i], seq[i + 1]):
            pairs.append(("one-way", i + 1))
        if i + 1 < n and stay_after[i] and fares.multi_city_ok(seq[i], seq[i + 1]):
            pairs.append(("multi-city", i + 1))
        if i == 0 and n > 1 and fares.round_trip_ok(seq[0], seq[-1]):
            pairs.append(("round-trip", n - 1))
        for kind, j in pairs:
            if ticket_of[j] is None:
                ticket_of[j] = next_id
                assign(i + 1, ticket_of, cost + fares.offer_price(kind, (seq[i], seq[j])),
                       next_id + 1)
                ticket_of[j] = None
        ticket_of[i] = None

    assign(0, [None] * n, 0, 0)
    return best[0]


def brute_force():
    deps = solver.DEPARTURES
    best = [float("inf")]
    count = [0]

    def extend(seq, stay_after, leg_flights, stays):
        last = seq[-1]
        here, t = last.dest, last.arrive
        if t.date() > solver.TRIP_END and here == "SFO" or t.date() > solver.TRIP_END + timedelta(days=1):
            return
        if here == "SFO":
            if (t.date() <= solver.TRIP_END and solver.MIN_STAYS <= len(stays)
                    and solver.MUST_VISIT & set(stays)):
                count[0] += 1
                cost = cheapest_tickets(seq, stay_after)
                if cost is not None:
                    best[0] = min(best[0], cost)
            return
        # Connect (at most 6 hours, at most 3 flights between stops).
        if leg_flights < solver.MAX_HOP_FLIGHTS:
            for l in deps.get(here, []):
                if t + solver.SAME_TICKET <= l.depart <= t + solver.MAX_CONNECT:
                    extend(seq + [l], stay_after + [False], leg_flights + 1, stays)
        # Stay 3-6 nights in a new Asian city.
        if here in solver.ASIA and here not in stays and len(stays) < solver.MAX_STAYS:
            for l in deps.get(here, []):
                nights = (l.depart.date() - t.date()).days
                if 3 <= nights <= 6:
                    extend(seq + [l], stay_after + [True], 1, stays + [here])

    for l in deps.get("SFO", []):
        if l.depart.date() >= solver.TRIP_START and l.depart.date() <= solver.TRIP_END:
            extend([l], [], 1, [])
    return best[0], count[0]


if __name__ == "__main__":
    ok = True
    for asia, others, start, end, stays in INSTANCES:
        restrict(asia, others, start, end, stays)
        ref, _ = solver.solve()
        brute, n = brute_force()
        match = ref == brute
        ok &= match
        print(f"{'OK  ' if match else 'FAIL'} {sorted(asia)} + {sorted(others)} "
              f"{start}..{end} stays {stays}: solver {ref}, brute force {brute} "
              f"({n} flight sequences)")
    sys.exit(0 if ok else 1)
