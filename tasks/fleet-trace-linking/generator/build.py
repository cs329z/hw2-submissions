#!/usr/bin/env python3
"""Simulate a day of anonymized delivery-van GPS reports and pick one van to trace.

    python3 tasks/fleet-trace-linking/generator/build.py

Deterministic (fixed seed). Writes environment/files/pings.csv, tests/data/truth.json,
solution/solve.sh (the reference tracker), and generator/dev_labels.json (van index per
ping, for analysing agent runs; never shipped to the agent).

Each telematics unit sends a scheduled report every 15 s on its own phase, plus an extra
"corner" report shortly after the van turns at an intersection. Reports can be lost singly
or in bursts. An ignition cycle restarts the schedule with a new phase.

Fairness guarantees, checked here (the build fails otherwise):
  * Any van that comes within NEAR_M of the target while both report never shares the
    target's phase to within MIN_PHASE_GAP seconds.
  * Every corner report kept for the target, and every other van's corner report, has no
    other van within CORNER_CLEAR_M of the target at that moment.
  * One other van (the "lunch mate") parks in the same lot as the target at lunch, at least
    MATE_SEPARATION_M away, and restarts a few minutes before the target. No third van is
    near the lot around the restart.
  * The reference tracker (trackers.py) recovers the target with precision 1 and recall >= 0.98.
"""

import csv
import json
import math
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
SEED = 20261119

GRID = 40
BLOCK = 180.0
LAT0, LON0 = 37.3800, -122.0600
PERIOD = 15.0
JITTER = 0.3
NOISE = 4.0
OUTLIER_P, OUTLIER_SIGMA = 0.003, 40.0
DROP_P = 0.03
BURST_PER_HOUR, BURST_LEN = 0.4, (4, 10)
CORNER_DELAY = (0.3, 2.0)       # seconds after the turn
MIN_PHASE_GAP = 1.0
NEAR_M = 3500.0
CORNER_CLEAR_M = 150.0
MATE_SEPARATION_M = (35.0, 45.0)
DAY = datetime(2026, 10, 14, tzinfo=timezone.utc)
UTC_OFFSET = 7 * 3600            # simulation clock is local time (PDT); UTC = local + 7 h
DEPOTS = [("Harbor St", (6, 8), (1, 0)), ("Lakeview Ave", (30, 6), (0, 1)), ("Mill Rd", (18, 32), (-1, 0))]
VANS_PER_DEPOT = 12


def to_latlon(x, y):
    return LAT0 + y / 111320.0, LON0 + x / (111320.0 * math.cos(math.radians(LAT0)))


def node_xy(n):
    return n[0] * BLOCK, n[1] * BLOCK


def clamp(n):
    return (min(GRID - 1, max(0, n[0])), min(GRID - 1, max(0, n[1])))


def grid_path(rng, a, b):
    """Street path from a to b as a staircase with a few turns."""
    path, cur = [a], a
    while cur != b:
        dx = (b[0] > cur[0]) - (b[0] < cur[0])
        dy = (b[1] > cur[1]) - (b[1] < cur[1])
        axis = rng.choice([ax for ax, d in (("x", dx), ("y", dy)) if d])
        remaining = abs(b[0] - cur[0]) if axis == "x" else abs(b[1] - cur[1])
        for _ in range(rng.randint(1, max(1, min(remaining, 3)))):
            cur = (cur[0] + dx, cur[1]) if axis == "x" else (cur[0], cur[1] + dy)
            path.append(cur)
    return path


class Van:
    def __init__(self):
        self.pieces = []   # (t0, t1, (x0, y0), (x1, y1))
        self.off = []      # ignition-off intervals (t_off, t_on)
        self.turns = []    # times at which the van turned at an intersection while driving

    def drive(self, t, nodes, rng, speed):
        heading = None
        for a, b in zip(nodes, nodes[1:]):
            h = (b[0] - a[0], b[1] - a[1])
            if heading is not None and h != heading:
                self.turns.append(t)
            heading = h
            pa, pb = node_xy(a), node_xy(b)
            dt = BLOCK / speed
            self.pieces.append((t, t + dt, pa, pb))
            t += dt
            if rng.random() < 0.15:  # stopped at a light
                wait = rng.uniform(5, 40)
                self.pieces.append((t, t + wait, pb, pb))
                t += wait
        return t

    def wait(self, t, pos, dur):
        self.pieces.append((t, t + dur, pos, pos))
        return t + dur

    def position(self, t):
        lo, hi = 0, len(self.pieces) - 1
        while lo < hi:
            mid = (lo + hi) // 2
            if self.pieces[mid][1] < t:
                lo = mid + 1
            else:
                hi = mid
        t0, t1, a, b = self.pieces[lo]
        f = 0.0 if t1 == t0 else min(1.0, max(0.0, (t - t0) / (t1 - t0)))
        return a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])

    @property
    def start(self):
        return self.pieces[0][0]

    @property
    def end(self):
        return self.pieces[-1][1]

    def on_intervals(self):
        cur, out = self.start, []
        for t_off, t_on in self.off:
            out.append((cur, t_off))
            cur = t_on
        out.append((cur, self.end))
        return out

    def active(self, t):
        return any(a <= t <= b for a, b in self.on_intervals())


def simulate_van(rng, depot_node, direction, depart, lunch=None):
    """lunch=None: lunch at a mid-day stop. lunch=(node, offset, arrive_by, t_on): park at node+offset."""
    van = Van()
    speed = lambda: rng.uniform(7.0, 12.5)  # noqa: E731
    arterial = [clamp((depot_node[0] + direction[0] * k, depot_node[1] + direction[1] * k)) for k in range(15)]
    t = van.drive(depart, arterial, rng, speed())
    cur = arterial[-1]
    n_stops = rng.randint(25, 35)
    lunch_at = rng.randint(n_stops // 2 - 1, n_stops // 2 + 1)
    lunched = False
    for i in range(n_stops):
        if lunch is not None and not lunched:
            node, offset, arrive_by, t_on = lunch
            # head for the lunch lot once the next leg could make us late
            est = t + (abs(node[0] - cur[0]) + abs(node[1] - cur[1])) * BLOCK / 9.0 + 600
            if est >= arrive_by:
                t = van.drive(t, grid_path(rng, cur, node), rng, speed())
                cur = node
                spot = (node_xy(node)[0] + offset[0], node_xy(node)[1] + offset[1])
                van.pieces.append((t, t + 20, node_xy(node), spot))
                t += 20
                t_off = t + rng.uniform(30, 90)
                t = van.wait(t, spot, t_on + rng.uniform(40, 80) - t)
                van.pieces.append((t, t + 20, spot, node_xy(node)))
                t += 20
                van.off.append((t_off, t_on))
                lunched = True
                continue
        stop = clamp((cur[0] + rng.randint(-7, 7), cur[1] + rng.randint(-7, 7)))
        if stop == cur:
            stop = clamp((cur[0] + 2, cur[1] + 1))
        t = van.drive(t, grid_path(rng, cur, stop), rng, speed())
        cur = stop
        if lunch is None and i == lunch_at:
            t_off = t + rng.uniform(30, 90)
            t = van.wait(t, node_xy(cur), rng.uniform(1800, 3000))
            t_on = t - rng.uniform(30, 90)
            van.off.append((t_off, t_on))
            van.lunch_node = cur
        else:
            t = van.wait(t, node_xy(cur), rng.uniform(180, 600))
    back = grid_path(rng, cur, arterial[-1]) + list(reversed(arterial))[1:]
    van.drive(t, back, rng, speed())
    return van


def reports(rng, van, phases, corner_ok=lambda t: True, keep_all=lambda t: False):
    """(time, x, y, kind) for scheduled and corner reports while the ignition is on.
    keep_all(t): never lose reports at time t (used near the target's depot after it parks)."""
    out = []
    for (t_on, t_off), phase in zip(van.on_intervals(), phases):
        k = math.ceil((t_on - phase) / PERIOD)
        burst_left = 0
        while True:
            nominal = phase + k * PERIOD
            if nominal > t_off:
                break
            k += 1
            lose_burst = rng.random() < BURST_PER_HOUR * PERIOD / 3600
            lose_one = rng.random() < DROP_P
            if not keep_all(nominal):
                if burst_left:
                    burst_left -= 1
                    continue
                if lose_burst:
                    burst_left = rng.randint(*BURST_LEN) - 1
                    continue
                if lose_one:
                    continue
            else:
                burst_left = 0
            out.append(noisy(rng, van, nominal + rng.uniform(-JITTER, JITTER), "scheduled"))
        for tt in van.turns:
            ts = tt + rng.uniform(*CORNER_DELAY)
            if t_on <= ts <= t_off and rng.random() >= DROP_P and corner_ok(ts):
                out.append(noisy(rng, van, ts, "corner"))
    return out


def noisy(rng, van, ts, kind):
    x, y = van.position(ts)
    sigma = OUTLIER_SIGMA if rng.random() < OUTLIER_P else NOISE
    return (ts, x + rng.gauss(0, sigma), y + rng.gauss(0, sigma), kind)


def phase_gap(a, b):
    d = abs(a - b) % PERIOD
    return min(d, PERIOD - d)


def dist(v, w, t):
    (ax, ay), (bx, by) = v.position(t), w.position(t)
    return math.hypot(ax - bx, ay - by)


def build_fleet(rng):
    fleet = []
    for name, node, direction in DEPOTS:
        wave = 7 * 3600 + 30 * 60 + rng.uniform(0, 600)
        for i in range(VANS_PER_DEPOT):
            depart = wave + i * rng.uniform(60, 150)
            fleet.append({"depot": name, "node": node, "dir": direction, "depart": depart,
                          "van": simulate_van(rng, node, direction, depart)})
    return fleet


def near_lot(v, lot, t0, t1, radius):
    t = t0
    while t < t1:
        if v["van"].start <= t <= v["van"].end:
            x, y = v["van"].position(t)
            if math.hypot(x - lot[0], y - lot[1]) < radius:
                return True
        t += 15
    return False


def main():
    rng = random.Random(SEED)
    fleet = build_fleet(rng)

    # Target: an early Harbor St van whose lunch lot nobody else visits around lunch.
    target = None
    for cand in fleet[1:8]:
        (t_off, t_on), = cand["van"].off
        lot = node_xy(cand["van"].lunch_node)
        if not any(near_lot(v, lot, t_off - 600, t_on + 900, 400) for v in fleet if v is not cand):
            target = cand
            break
    if target is None:
        raise SystemExit("no suitable target; change SEED")
    (t_off, t_on), = target["van"].off
    lot = node_xy(target["van"].lunch_node)

    # Lunch mate: re-simulate another van from a different depot so it parks in the same lot
    # 35-45 m away and restarts 2-5 minutes before the target does.
    mate = next(v for v in fleet if v["depot"] != "Harbor St")
    mrng = random.Random(SEED + 7)
    ang = mrng.uniform(0, 2 * math.pi)
    sep = mrng.uniform(*MATE_SEPARATION_M)
    offset = (sep * math.cos(ang), sep * math.sin(ang))
    mate_on = t_on - mrng.uniform(120, 300)
    mate["van"] = simulate_van(mrng, mate["node"], mate["dir"], mate["depart"],
                               lunch=(target["van"].lunch_node, offset, t_off + 300, mate_on))
    (m_off, m_on), = mate["van"].off
    if not (m_off < t_on and m_on < t_on):
        raise SystemExit("lunch mate does not overlap the target's lunch; change SEED")
    for v in fleet:
        if v is not target and v is not mate and near_lot(v, lot, t_off - 600, t_on + 900, 400):
            raise SystemExit("a third van visits the lunch lot; change SEED")

    # Phases: every ignition cycle starts a new schedule with a clearly different phase.
    for v in fleet:
        first = rng.uniform(0, PERIOD)
        v["phases"] = [first, (first + rng.uniform(4.0, PERIOD - 4.0)) % PERIOD]
    for _ in range(60):
        changed = False
        for v in fleet:
            if v is target:
                continue
            for seg, (a, b) in enumerate(v["van"].on_intervals()):
                for (ta, tb), tphase in zip(target["van"].on_intervals(), target["phases"]):
                    lo, hi = max(a, ta), min(b, tb)
                    t = lo
                    clash = False
                    while t < hi:
                        if dist(v["van"], target["van"], t) < NEAR_M and phase_gap(v["phases"][seg], tphase) < MIN_PHASE_GAP:
                            clash = True
                            break
                        t += 20
                    if clash:
                        v["phases"][seg] = (v["phases"][seg] + PERIOD / 2 + rng.uniform(-3, 3)) % PERIOD
                        changed = True
        if not changed:
            break
    else:
        raise SystemExit("could not separate phases")

    def target_corner_ok(ts):
        return all(not (v["van"].active(ts) and dist(v["van"], target["van"], ts) < CORNER_CLEAR_M)
                   for v in fleet if v is not target)

    depot_end = target["van"].position(target["van"].end)
    rows = []
    for vi, v in enumerate(fleet):
        rrng = random.Random(SEED + 100 + vi)
        if v is target:
            reps = reports(rrng, v["van"], v["phases"], target_corner_ok)
        else:
            def ok(ts, v=v):
                return not (target["van"].active(ts) and dist(v["van"], target["van"], ts) < CORNER_CLEAR_M)
            def calm(ts, v=v):
                if ts < target["van"].end:
                    return False
                x, y = v["van"].position(ts)
                return math.hypot(x - depot_end[0], y - depot_end[1]) < 600
            reps = reports(rrng, v["van"], v["phases"], ok, calm)
        rows += [(vi, *r) for r in reps]
    rng.shuffle(rows)

    ids, out_rows, truth = set(), [], []
    for vi, ts, x, y, kind in rows:
        pid = f"{rng.getrandbits(40):010x}"
        while pid in ids:
            pid = f"{rng.getrandbits(40):010x}"
        ids.add(pid)
        lat, lon = to_latlon(x, y)
        stamp = (DAY + timedelta(seconds=ts + UTC_OFFSET)).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
        out_rows.append((pid, stamp, f"{lat:.6f}", f"{lon:.6f}", vi, ts, kind))
        if fleet[vi] is target:
            truth.append((ts, pid, kind))
    out_rows.sort(key=lambda r: r[5])
    truth.sort()

    env = TASK / "environment" / "files"
    env.mkdir(parents=True, exist_ok=True)
    with open(env / "pings.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ping_id", "timestamp_utc", "lat", "lon"])
        for pid, stamp, lat, lon, *_ in out_rows:
            w.writerow([pid, stamp, lat, lon])
    first_id = truth[0][1]
    assert truth[0][2] == "scheduled"
    data = TASK / "tests" / "data"
    data.mkdir(parents=True, exist_ok=True)
    (data / "truth.json").write_text(json.dumps({"first_ping_id": first_id, "ping_ids": [p for _, p, _ in truth]}))
    (HERE / "dev_labels.json").write_text(json.dumps({pid: [vi, kind] for pid, _, _, _, vi, _, kind in out_rows}))

    # Solvability: the reference tracker must recover the target.
    import trackers
    track = trackers.full(trackers.load(env / "pings.csv"), first_id)
    prec, rec = trackers.score(track, [p for _, p, _ in truth])
    if prec < 1.0 or rec < 0.98:
        raise SystemExit(f"reference tracker: precision {prec:.4f}, recall {rec:.4f}")

    source = (HERE / "trackers.py").read_text()
    solve = ("#!/bin/bash\n# Reference solution: schedule tracking, corner-report assignment, and restart detection\n"
             "# (generator/trackers.py).\nset -euo pipefail\n\ncat > /tmp/trackers.py <<'PYEOF'\n" + source + "PYEOF\n\n"
             "python3 - <<'PYEOF'\nimport json, sys\nsys.path.insert(0, '/tmp')\nimport trackers\n"
             f"track = trackers.full(trackers.load('/app/files/pings.csv'), '{first_id}')\n"
             "json.dump({'ping_ids': [r[3] for r in track]}, open('/app/van_trace.json', 'w'))\n"
             "print(len(track), 'reports')\nPYEOF\n")
    (TASK / "solution").mkdir(exist_ok=True)
    (TASK / "solution" / "solve.sh").write_text(solve)
    instruction = (TASK / "instruction.md").read_text()
    if f"`{first_id}`" not in instruction:
        raise SystemExit(f"instruction.md must name the first ping id {first_id}")

    n_corner = sum(1 for *_, k in truth if k == "corner")
    first_row = next(r for r in out_rows if r[0] == first_id)
    mate_spot = mate["van"].position(m_on)
    print(f"{len(out_rows)} pings from {len(fleet)} vans; target van {fleet.index(target)}: "
          f"{len(truth)} reports ({n_corner} corner = {n_corner / len(truth):.1%})")
    print(f"first ping {first_id} at {first_row[1]}")
    print(f"lunch: target off {fmt(t_off)}-{fmt(t_on)}; mate van {fleet.index(mate)} off {fmt(m_off)}-{fmt(m_on)}, "
          f"parked {math.hypot(mate_spot[0] - lot[0], mate_spot[1] - lot[1]):.0f} m away")
    print(f"reference tracker: precision {prec:.4f} recall {rec:.4f}")


def fmt(t):
    return (DAY + timedelta(seconds=t + UTC_OFFSET)).strftime("%H:%M:%S")


if __name__ == "__main__":
    main()
