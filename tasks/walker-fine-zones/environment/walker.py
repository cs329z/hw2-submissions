"""Simulated walker. Only `heading` and `queries_used` are part of the interface."""
import json
import math
from pathlib import Path

_P = json.loads((Path(__file__).resolve().parent / 'walker_params.json').read_text())
_GOALS = [(g['x'], g['y'], g['desire']) for g in _P['goals']]
_EXPONENT = _P['p']
QUERY_LIMIT = 40_000
_count = 0


def heading(x, y):
    """Direction the walker sets off in from (x, y): degrees counter-clockwise from
    the +x axis, in (-180, 180], as logged by the tracker (rounded to 0.01)."""
    global _count
    x, y = float(x), float(y)
    if not (0.0 <= x <= 1.0 and 0.0 <= y <= 1.0):
        raise ValueError('position outside the arena')
    _count += 1
    if _count > QUERY_LIMIT:
        raise RuntimeError('query limit exceeded')
    px = py = 0.0
    for gx, gy, desire in _GOALS:
        dx, dy = gx - x, gy - y
        dist = math.hypot(dx, dy)
        if dist == 0.0:
            return 0.0
        pull = desire / dist ** _EXPONENT
        px += pull * dx / dist
        py += pull * dy / dist
    return round(math.degrees(math.atan2(py, px)), 2)


def queries_used():
    return _count
