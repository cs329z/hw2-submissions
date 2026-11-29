"""Authoring tool: generates the example walker and the hidden walkers.

Every walker satisfies the guarantees stated in instruction.md. In "tight" walkers
half of the goals have their desire lowered until the guaranteed zone around them
(radius 0.002, heading within 30 degrees of the goal) only just holds.
"""
import json
import math
import random
from pathlib import Path

ZONE, MIN_SEP, MIN_DESIRE = 0.002, 0.1, 0.002


def pull(goals, p, x, y):
    px = py = 0.0
    for gx, gy, w in goals:
        d = math.hypot(gx - x, gy - y)
        px += w * (gx - x) / d ** (p + 1)
        py += w * (gy - y) / d ** (p + 1)
    return px, py


def zone_ok(goals, p, k, limit=28.0):
    gx, gy, _ = goals[k]
    for r in (ZONE * 1.02, ZONE * 0.6, ZONE * 0.25):
        for i in range(48):
            a = 2 * math.pi * i / 48
            x, y = gx + r * math.cos(a), gy + r * math.sin(a)
            px, py = pull(goals, p, x, y)
            dev = math.atan2(py, px) - math.atan2(gy - y, gx - x)
            dev = abs((dev + math.pi) % (2 * math.pi) - math.pi)
            if math.degrees(dev) > limit:
                return False
    return True


def attempt(rng, count, p, tight):
    while True:
        goals = []
        while len(goals) < count:
            x, y = rng.uniform(0.1, 0.9), rng.uniform(0.1, 0.9)
            if all(math.hypot(x - g[0], y - g[1]) >= MIN_SEP for g in goals):
                goals.append([x, y, 1.0])
        if all(zone_ok(goals, p, k) for k in range(count)):
            break
    order = list(range(count))
    rng.shuffle(order)
    snug = set(order[:count // 2]) if tight else set()
    for k in order[:-1]:  # the last goal keeps desire 1
        lo, hi = MIN_DESIRE, 1.0
        goals[k][2] = lo
        if zone_ok(goals, p, k):
            hi = lo
        else:
            for _ in range(40):
                mid = (lo + hi) / 2
                goals[k][2] = mid
                if zone_ok(goals, p, k):
                    hi = mid
                else:
                    lo = mid
        goals[k][2] = hi * 1.02 if k in snug else hi + (1.0 - hi) * rng.uniform(0.3, 1.0)
    if not all(zone_ok(goals, p, k) for k in range(count)):
        return None  # pulls from other goals can cancel, so lowering one may break another
    return dict(p=p, goals=[dict(x=g[0], y=g[1], desire=g[2]) for g in goals])


def make(seed, count, p, tight):
    rng = random.Random(seed)
    while True:
        walker = attempt(rng, count, p, tight)
        if walker:
            return walker


HIDDEN = [(101, 3, 1.0, False), (112, 6, 1.05, True), (113, 8, 1.3, True), (105, 10, 1.2, True),
          (114, 9, 1.6, True), (106, 10, 2.6, True)]

if __name__ == '__main__':
    root = Path(__file__).resolve().parent
    (root / 'environment/walker_params.json').write_text(json.dumps(make(7, 4, 2.0, False), indent=1))
    (root / 'tests/hidden_walkers.json').write_text(json.dumps([make(*h) for h in HIDDEN], indent=1))
    print('written')
