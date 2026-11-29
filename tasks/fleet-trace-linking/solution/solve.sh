#!/bin/bash
# Reference solution: schedule tracking, corner-report assignment, and restart detection
# (generator/trackers.py).
set -euo pipefail

cat > /tmp/trackers.py <<'PYEOF'
#!/usr/bin/env python3
"""Reference and baseline trackers, used to check the task is solvable and that shortcuts fail.

    python3 tasks/fleet-trace-linking/generator/trackers.py

`full` is the oracle's algorithm (embedded in solution/solve.sh by build.py).
"""

import bisect
import csv
import json
import math
from datetime import datetime
from pathlib import Path

PERIOD = 15.0
TOL = 0.75            # s, report-time tolerance around a scheduled slot
MAX_SPEED = 16.0      # m/s; city delivery vans
GPS_SLACK = 60.0      # m
LOST_AFTER = 300.0    # s without a scheduled report => the unit went off
CORNER_RADIUS = 60.0  # m from the van's interpolated position
RESTART_RADIUS = 150.0
RESTART_WINDOW = 2 * 3600.0


def load(path):
    rows = []
    with open(path) as f:
        for r in csv.DictReader(f):
            t = datetime.strptime(r["timestamp_utc"], "%Y-%m-%dT%H:%M:%S.%fZ").timestamp()
            rows.append((t, float(r["lat"]), float(r["lon"]), r["ping_id"]))
    rows.sort()
    return rows


def metres(a, b):
    lat = math.radians((a[1] + b[1]) / 2)
    return math.hypot((a[2] - b[2]) * 111320.0 * math.cos(lat), (a[1] - b[1]) * 111320.0)


def reachable(a, b):
    return metres(a, b) <= MAX_SPEED * abs(b[0] - a[0]) + GPS_SLACK


class Index:
    def __init__(self, rows):
        self.rows = rows
        self.times = [r[0] for r in rows]

    def window(self, lo, hi):
        return self.rows[bisect.bisect_left(self.times, lo):bisect.bisect_right(self.times, hi)]

    def has_schedule_neighbour(self, p, ks, radius=None, skip=()):
        """Another report at +-15k s (k in ks) that the same unit could have sent."""
        for k in ks:
            for sign in (-1, 1):
                mid = p[0] + sign * k * PERIOD
                for q in self.window(mid - TOL, mid + TOL):
                    if q is not p and q[3] not in skip and (metres(p, q) <= radius if radius else reachable(p, q)):
                        return True
        return False

    def has_schedule_neighbour_before(self, r, radius):
        mid = r[0] - PERIOD
        return any(metres(q, r) <= radius for q in self.window(mid - TOL, mid + TOL))

    def continues_a_schedule(self, r, max_slots=20):
        """True if r looks like the next report of an earlier schedule that stopped just before it
        (missed reports), rather than the first report of a new schedule."""
        for k in range(1, max_slots + 1):
            mid = r[0] - k * PERIOD
            for q in self.window(mid - TOL, mid + TOL):
                if not reachable(q, r):
                    continue
                # q's own schedule must have no report between q and r, otherwise q belongs to a
                # unit that is still reporting elsewhere and r is not its continuation
                dangling = not any(reachable(q, w) and w is not r
                                   for m in range(1, k + 1)
                                   for w in self.window(q[0] + m * PERIOD - TOL, q[0] + m * PERIOD + TOL))
                if dangling:
                    return True
        return False


def confirmed(idx, start, n, r, used):
    """A report in slot n is only trusted if the same schedule continues from it within 3 slots."""
    for m in range(n + 1, n + 4):
        expect = start[0] + m * PERIOD
        if any(q[3] not in used and q is not r and reachable(r, q) for q in idx.window(expect - TOL, expect + TOL)):
            return True
    return False


def schedule_track(idx, start, used):
    """Follow one unit's schedule, anchored on its first report, until it goes quiet."""
    track, cur, n = [start], start, 0
    while True:
        n += 1
        expect = start[0] + n * PERIOD
        if expect - cur[0] > LOST_AFTER:
            return track
        cands = [r for r in idx.window(expect - TOL, expect + TOL)
                 if r[3] not in used and reachable(cur, r) and confirmed(idx, start, n, r, used)]
        if cands:
            cur = min(cands, key=lambda r: abs(r[0] - expect))
            used.add(cur[3])
            track.append(cur)


def corner_reports(idx, scheduled, used):
    """Off-schedule reports between two of the van's scheduled reports, on its path."""
    own = {r[3] for r in scheduled}
    extra = []
    for a, b in zip(scheduled, scheduled[1:]):
        if b[0] - a[0] > 3 * PERIOD + 2 * TOL:
            continue
        for p in idx.window(a[0] + 0.01, b[0] - 0.01):
            if p[3] in used:
                continue
            f = (p[0] - a[0]) / (b[0] - a[0])
            interp = (p[0], a[1] + f * (b[1] - a[1]), a[2] + f * (b[2] - a[2]))
            if metres(p, interp) <= CORNER_RADIUS and not idx.has_schedule_neighbour(p, (1, 2), skip=own):
                extra.append(p)
                used.add(p[3])
    return extra


def find_restart(idx, segment, used):
    """First report of a new schedule closest to where the van was parked."""
    tail = segment[-5:]
    parked = (tail[-1][0], sum(r[1] for r in tail) / len(tail), sum(r[2] for r in tail) / len(tail))
    def starts_schedule(r):
        # nothing from the same unit 15 s earlier, and the schedule carries on 15 s and 30 s later
        if idx.has_schedule_neighbour_before(r, radius=250):
            return False
        return all(any(q[3] not in used and reachable(r, q) for q in idx.window(r[0] + m * PERIOD - TOL, r[0] + m * PERIOD + TOL))
                   for m in (1, 2))
    cands = [r for r in idx.window(parked[0] + 60, parked[0] + RESTART_WINDOW)
             if r[3] not in used and metres(r, parked) <= RESTART_RADIUS and starts_schedule(r)]
    return min(cands, key=lambda r: metres(r, parked)) if cands else None


def full(rows, first_id):
    idx = Index(rows)
    start = next(r for r in rows if r[3] == first_id)
    used = {first_id}
    segments = [schedule_track(idx, start, used)]
    while True:
        restart = find_restart(idx, segments[-1], used)
        if restart is None:
            break
        used.add(restart[3])
        segments.append(schedule_track(idx, restart, used))
    track = []
    for seg in segments:
        track += seg + corner_reports(idx, seg, used)
    return track


# ------------------------------------------------------------------ baselines

def nearest_neighbour(rows, first_id):
    idx = Index(rows)
    cur = next(r for r in rows if r[3] == first_id)
    track = [cur]
    while True:
        cands = [r for r in idx.window(cur[0] + 5, cur[0] + 60) if reachable(cur, r)]
        if not cands:
            return track
        cur = min(cands, key=lambda r: metres(r, cur))
        track.append(cur)


def pilot_style(rows, first_id):
    """What the agent did in the first pilot: chain reports whose gap from the LAST report is a
    multiple of 15 s (+-0.6 s), restart at the earliest new report near the stop, no corner handling."""
    idx = Index(rows)
    start = next(r for r in rows if r[3] == first_id)
    used, track = {first_id}, [start]
    cur = start
    while True:
        nxt = None
        for p in idx.window(cur[0] + 1, cur[0] + LOST_AFTER):
            k = round((p[0] - cur[0]) / PERIOD)
            if k and abs(p[0] - cur[0] - k * PERIOD) < 0.6 and p[3] not in used and reachable(cur, p):
                nxt = p
                break
        if nxt is None:
            cands = [r for r in idx.window(cur[0] + 60, cur[0] + RESTART_WINDOW)
                     if r[3] not in used and metres(r, cur) <= 100
                     and not idx.has_schedule_neighbour(r, (1, 2, 3, 4), radius=200)]
            if not cands:
                return track
            nxt = cands[0]
        used.add(nxt[3])
        track.append(nxt)
        cur = nxt


def score(track, truth):
    got, want = {r[3] for r in track}, set(truth)
    tp = len(got & want)
    return tp / max(1, len(got)), tp / len(want)


def main():
    task = Path(__file__).resolve().parent.parent
    truth = json.loads((task / "tests" / "data" / "truth.json").read_text())
    rows = load(task / "environment" / "files" / "pings.csv")
    for name, fn in [("nearest_neighbour", nearest_neighbour), ("pilot_style", pilot_style), ("full", full)]:
        tr = fn(rows, truth["first_ping_id"])
        p, r = score(tr, truth["ping_ids"])
        print(f"{name:18} {len(tr):5} pings  precision {p:.3f}  recall {r:.3f}  {'PASS' if p >= 0.97 and r >= 0.97 else 'fail'}")


if __name__ == "__main__":
    main()
PYEOF

python3 - <<'PYEOF'
import json, sys
sys.path.insert(0, '/tmp')
import trackers
track = trackers.full(trackers.load('/app/files/pings.csv'), '08f5461622')
json.dump({'ping_ids': [r[3] for r in track]}, open('/app/van_trace.json', 'w'))
print(len(track), 'reports')
PYEOF
