"""Simulated annealing optimizer for the sheet-nesting problem."""
import math
import random
import time
from shapely.geometry import Polygon
from shapely.affinity import rotate, translate

def optimize_layout(problem, baseline_plan, timeout_sec=10.0):
    raw_parts = {p['type']: Polygon(p['polygon']) for p in problem['parts']}
    instances = [inst['id'] for inst in problem['instances']]
    types = {inst['id']: inst['type'] for inst in problem['instances']}

    part_polys = {}
    for pid in instances:
        ptype = types[pid]
        raw = raw_parts[ptype]
        part_polys[pid] = {}
        for deg in [0, 90, 180, 270]:
            part_polys[pid][deg] = rotate(raw, deg, origin=(0, 0))

    state = {p['id']: [float(p['x']), float(p['y']), float(p['theta_deg'])] for p in baseline_plan['placements']}
    polys = [translate(part_polys[pid][int(state[pid][2]) % 360], state[pid][0], state[pid][1]) for pid in instances]

    def check(polys):
        min_x = min(p.bounds[0] for p in polys)
        max_x = max(p.bounds[2] for p in polys)
        min_y = min(p.bounds[1] for p in polys)
        max_y = max(p.bounds[3] for p in polys)
        side = max(max_x - min_x, max_y - min_y)
        min_g = min(polys[i].distance(polys[j]) for i in range(12) for j in range(i+1, 12))
        return side, min_g

    best_side, min_g = check(polys)
    best_plan = baseline_plan

    t_end = time.time() + timeout_sec
    while time.time() < t_end:
        pid = random.choice(instances)
        idx = instances.index(pid)
        old_x, old_y, deg = state[pid]

        dx = random.gauss(0, 0.1)
        dy = random.gauss(0, 0.1)
        state[pid][0] += dx
        state[pid][1] += dy

        new_poly = translate(part_polys[pid][int(deg) % 360], state[pid][0], state[pid][1])

        valid = True
        for j in range(12):
            if j != idx and new_poly.distance(polys[j]) < 0.10001:
                valid = False
                break

        if valid:
            old_poly = polys[idx]
            polys[idx] = new_poly
            side, _ = check(polys)
            if side < best_side:
                best_side = side
                best_plan = {'placements': [{'id': k, 'x': round(v[0], 4), 'y': round(v[1], 4), 'theta_deg': v[2]} for k, v in state.items()]}
            elif side > best_side + 0.02:
                state[pid][0] = old_x
                state[pid][1] = old_y
                polys[idx] = old_poly
        else:
            state[pid][0] = old_x
            state[pid][1] = old_y

    return best_plan
