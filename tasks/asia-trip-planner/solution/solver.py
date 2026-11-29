"""Exact reference solver for asia-trip-planner.

Run from the repository root:

    uv run python tasks/asia-trip-planner/solution/solver.py

It reads the full fare data (environment/flights/fares.py), finds the
cheapest itinerary satisfying instruction.md, and writes:
  solution/answer.json   the optimal tickets, used by solve.sh
  tests/expected.json    the optimal cost, used by the verifier

How it works. A trip is SFO -> stay 1 -> ... -> stay k -> SFO. The flights
between two consecutive anchors form a "hop": a chain of flights joined by
connections of at most 6 hours. Ticket prices are sums of per-flight fare
components, so the only tickets that couple different hops are multi-city
(last flight into a stay + first flight out of it) and round-trip (first and
last flight of the whole trip). Each hop is solved by a shortest-path DP over
flights that also reports how its first and last flights were ticketed. The
trip is then a depth-first branch-and-bound over sequences of hops, pruned
with a lower bound computed by the same search with the distinct-cities rule
relaxed.
"""

from __future__ import annotations

import bisect
import heapq
import json
import sys
from collections import defaultdict
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "environment" / "flights"))
import fares  # noqa: E402
from fares import AIRPORTS, Listing, component  # noqa: E402

TRIP_START = date(2026, 12, 14)  # first departure from SFO, SFO local date
TRIP_END = date(2027, 1, 9)  # final arrival at SFO, SFO local date
MIN_STAYS, MAX_STAYS = 4, 5
MIN_NIGHTS, MAX_NIGHTS = 3, 6
MUST_VISIT = {"TYO", "SEL"}
SAME_TICKET = timedelta(minutes=60)
SEPARATE_TICKETS = timedelta(minutes=180)
MAX_CONNECT = timedelta(hours=6)
# instruction.md allows at most 3 flights between stops. `--max-hop-flights N`
# overrides it for experiments.
MAX_HOP_FLIGHTS = int(sys.argv[sys.argv.index("--max-hop-flights") + 1]) if (
    "--max-hop-flights" in sys.argv) else 3
ASIA = {c for c, a in AIRPORTS.items() if a[1] == "Asia"}

# Features that can be switched off (`--ban X,Y`) to measure how much each one
# is worth: round-trip, open-jaw, multi-city, connecting one-way tickets
# ("ow2"), codeshare listings, connections between separate tickets
# ("self-transfer"), and connections outside Asia ("non-asia").
BANNED = set(sys.argv[sys.argv.index("--ban") + 1].split(",")) if "--ban" in sys.argv else set()

LISTINGS = fares.build_listings()
DEPARTURES: dict[str, list[Listing]] = defaultdict(list)
for _l in sorted(LISTINGS, key=lambda l: l.depart):
    if "codeshare" in BANNED and _l.operated_by != _l.flight_id:
        continue
    DEPARTURES[_l.origin].append(_l)
DEPART_TIMES = {a: [l.depart for l in ls] for a, ls in DEPARTURES.items()}


def departures_between(airport, lo, hi):
    times = DEPART_TIMES.get(airport, [])
    i = bisect.bisect_left(times, lo)
    j = bisect.bisect_right(times, hi)
    return DEPARTURES[airport][i:j]


# ---------------------------------------------------------------------------
# Hops
# ---------------------------------------------------------------------------
# A path is a tuple of (listing idx, tag). Tags say how the flight is ticketed:
#   ow   one-way, alone         ow2a/ow2b  one-way connection, first/second
#   mc1  multi-city, 1st flight  mc2       multi-city, 2nd flight
#   rt1  round-trip outbound     rt2       round-trip return


@lru_cache(maxsize=None)
def hop(origin: str, day: date, start: tuple) -> dict:
    """Cheapest ways to fly from `origin`, first flight departing on local
    `day`, to the next anchor.

    `start` says how the first flight is ticketed: ("free",), ("mc", alliance)
    to finish a multi-city ticket, or ("rt", open_jaw) to start a round trip.
    Returns {(dest, arrival local date, end, rt): (cost, path)} where `end` is
    "closed", ("mc", alliance) if the last flight starts a multi-city ticket,
    or ("rt", alliance, from, open_jaw) if it finishes a round trip, and `rt`
    is (alliance, first destination, open_jaw) for round-trip starts.
    """
    ends: dict = {}
    labels: dict = {}  # (idx, open_ow2, rt, flights so far) -> (cost, path)
    heap: list = []
    counter = iter(range(10**9))

    def end(l: Listing, kind, rt, cost, path):
        if l.dest == origin or len(path) > MAX_HOP_FLIGHTS:
            return
        key = (l.dest, l.arrive.date(), kind, rt)
        if key not in ends or cost < ends[key][0]:
            ends[key] = (cost, path)

    def push(l: Listing, open_ow2: bool, rt, cost, path):
        if len(path) > MAX_HOP_FLIGHTS:
            return
        key = (l.idx, open_ow2, rt, len(path))
        if key not in labels or cost < labels[key][0]:
            labels[key] = (cost, path)
            heapq.heappush(heap, (l.arrive, next(counter), key))

    def take_free(l: Listing, rt, cost, path):
        """Take `l` on a ticket of its own (or starting a one-way connection)."""
        push(l, False, rt, cost + l.fare, path + ((l.idx, "ow"),))
        if l.alliance:
            if "ow2" not in BANNED:
                push(l, True, rt, cost + component(l, "one-way"), path + ((l.idx, "ow2a"),))
            if l.dest in ASIA and "multi-city" not in BANNED:
                end(l, ("mc", l.alliance), rt, cost + component(l, "multi-city"),
                    path + ((l.idx, "mc1"),))
            if l.dest == "SFO" and rt is None:
                for oj in (False, True):
                    kind = "open-jaw" if oj else "round-trip"
                    if kind in BANNED:
                        continue
                    end(l, ("rt", l.alliance, l.origin, oj), None,
                        cost + component(l, kind), path + ((l.idx, "rt2"),))

    lo = fares.datetime(day.year, day.month, day.day, tzinfo=fares.tz(origin))
    for l in departures_between(origin, lo, lo + timedelta(days=1) - timedelta(seconds=1)):
        if start[0] == "free":
            take_free(l, None, 0, ())
        elif start[0] == "mc":
            if l.alliance == start[1]:
                push(l, False, None, component(l, "multi-city"), ((l.idx, "mc2"),))
        elif start[0] == "rt" and l.alliance and (
            ("open-jaw" if start[1] else "round-trip") not in BANNED
        ):
            kind = "open-jaw" if start[1] else "round-trip"
            push(l, False, (l.alliance, l.dest, start[1]), component(l, kind), ((l.idx, "rt1"),))

    while heap:
        _, _, key = heapq.heappop(heap)
        idx, open_ow2, rt, _ = key
        cost, path = labels[key]
        l = LISTINGS[idx]
        if open_ow2:
            for nxt in departures_between(l.dest, l.arrive + SAME_TICKET, l.arrive + MAX_CONNECT):
                if fares.one_way_pair_ok(l, nxt) and not (
                    "non-asia" in BANNED and l.dest not in ASIA
                ):
                    push(nxt, False, rt, cost + component(nxt, "one-way"),
                         path + ((nxt.idx, "ow2b"),))
            continue
        if l.dest in ASIA or l.dest == "SFO":
            end(l, "closed", rt, cost, path)
        if l.dest == "SFO":
            continue  # the trip may not connect through SFO
        if "self-transfer" in BANNED or ("non-asia" in BANNED and l.dest not in ASIA):
            continue
        for nxt in departures_between(l.dest, l.arrive + SEPARATE_TICKETS, l.arrive + MAX_CONNECT):
            take_free(nxt, rt, cost, path)
    return ends


def hops_from(city: str, arrived: date, inbound) -> list:
    """All (nights, key, cost, path) continuing from a stay in `city`."""
    start = ("mc", inbound[1]) if inbound != "closed" else ("free",)
    out = []
    for nights in range(MIN_NIGHTS, MAX_NIGHTS + 1):
        for key, (cost, path) in hop(city, arrived + timedelta(days=nights), start).items():
            out.append((nights, key, cost, path))
    return out


def final_ok(key, rt) -> bool:
    dest, arrived, end, _ = key
    if dest != "SFO" or arrived > TRIP_END:
        return False
    if rt is None:
        return end == "closed"
    alliance, first_dest, oj = rt
    return (end != "closed" and end[0] == "rt" and end[1] == alliance
            and end[3] == oj and (end[2] != first_dest) == oj)


# ---------------------------------------------------------------------------
# Trip search
# ---------------------------------------------------------------------------


@lru_cache(maxsize=None)
def bound(city: str, arrived: date, inbound, stays: int, has_must: bool, rt) -> float:
    """Lower bound on the cost of finishing the trip from a stay in `city`
    (exact except that cities may repeat)."""
    best = float("inf")
    for _, key, cost, _ in hops_from(city, arrived, inbound):
        dest, when, end, _ = key
        if dest == "SFO":
            if stays >= MIN_STAYS and has_must and final_ok(key, rt):
                best = min(best, cost)
        elif stays < MAX_STAYS and not (isinstance(end, tuple) and end[0] == "rt"):
            best = min(best, cost + bound(dest, when, end, stays + 1,
                                          has_must or dest in MUST_VISIT, rt))
    return best


def solve():
    best = [float("inf"), None]

    def search(city, arrived, inbound, visited, rt, cost, path):
        if cost + bound(city, arrived, inbound, len(visited), bool(visited & MUST_VISIT),
                        rt) >= best[0]:
            return
        children = []
        for _, key, hcost, hpath in hops_from(city, arrived, inbound):
            dest, when, end, _ = key
            total = cost + hcost
            if dest == "SFO":
                if (len(visited) >= MIN_STAYS and visited & MUST_VISIT and final_ok(key, rt)
                        and total < best[0]):
                    best[0], best[1] = total, path + hpath
                    print(f"  incumbent ${total}", file=sys.stderr, flush=True)
            elif dest not in visited and len(visited) < MAX_STAYS and not (
                isinstance(end, tuple) and end[0] == "rt"
            ):
                seen = visited | {dest}
                lb = total + bound(dest, when, end, len(seen), bool(seen & MUST_VISIT), rt)
                children.append((lb, dest, when, end, seen, total, path + hpath))
        for lb, dest, when, end, seen, total, p in sorted(children, key=lambda c: c[0]):
            if lb < best[0]:
                search(dest, when, end, seen, rt, total, p)

    starts = []
    day = TRIP_START
    while day <= TRIP_END:
        for start in (("free",), ("rt", False), ("rt", True)):
            for key, (cost, path) in hop("SFO", day, start).items():
                dest, when, end, rt = key
                if dest in ASIA and not (isinstance(end, tuple) and end[0] == "rt"):
                    seen = frozenset({dest})
                    lb = cost + bound(dest, when, end, 1, dest in MUST_VISIT, rt)
                    starts.append((lb, dest, when, end, seen, rt, cost, path))
        day += timedelta(days=1)
    starts.sort(key=lambda s: s[0])
    for lb, dest, when, end, seen, rt, cost, path in starts:
        if lb < best[0]:
            search(dest, when, end, seen, rt, cost, path)
    return best[0], best[1]


def tickets(path) -> list[tuple[str, list[str]]]:
    """Group a tagged flight path into (kind, [flight_id, ...]) tickets."""
    out, pending = [], {}
    for idx, tag in path:
        fid = LISTINGS[idx].flight_id
        if tag == "ow":
            out.append(("one-way", [fid]))
        elif tag in ("ow2a", "mc1", "rt1"):
            pending[tag] = fid
        elif tag == "ow2b":
            out.append(("one-way", [pending.pop("ow2a"), fid]))
        elif tag == "mc2":
            out.append(("multi-city", [pending.pop("mc1"), fid]))
        elif tag == "rt2":
            out.append(("round-trip", [pending.pop("rt1"), fid]))
    assert not pending, pending
    return out


if __name__ == "__main__":
    import time

    t0 = time.time()
    cost, path = solve()
    elapsed = time.time() - t0
    result = tickets(path)
    print(f"optimal cost ${cost} ({elapsed:.1f}s)")
    for idx, tag in path:
        l = LISTINGS[idx]
        print(f"  {tag:5} {l.flight_id:16} {l.origin}->{l.dest}  "
              f"{l.depart:%m-%d %H:%M}{l.depart:%z} -> {l.arrive:%m-%d %H:%M}{l.arrive:%z}")
    by_id = {l.flight_id: l for l in LISTINGS}
    for kind, ids in result:
        price = fares.offer_price(kind, tuple(by_id[i] for i in ids))
        print(f"  {kind:10} {price:5}  {' + '.join(ids)}")
    if "--write" in sys.argv:
        (TASK / "solution" / "answer.json").write_text(
            json.dumps({"cost": cost, "tickets": [
                {"kind": k, "flights": [{"flight_id": i, "origin": by_id[i].origin,
                                         "destination": by_id[i].dest} for i in ids]}
                for k, ids in result]}, indent=2) + "\n")
        (TASK / "tests" / "expected.json").write_text(json.dumps({"optimal_cost": cost}) + "\n")
