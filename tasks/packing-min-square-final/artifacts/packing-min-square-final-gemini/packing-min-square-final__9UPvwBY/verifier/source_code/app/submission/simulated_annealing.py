"""Simulated Annealing nesting optimizer for 2D irregular polygons."""
import math
import random
import time
from geometry import transform

def part_bounds_penalty(poly, side):
    minx, miny, maxx, maxy = poly.bounds
    p = 0.0
    if minx < 0:
        p += -minx
    if miny < 0:
        p += -miny
    if maxx > side:
        p += maxx - side
    if maxy > side:
        p += maxy - side
    return p

def pair_penalty(p1, p2, min_gap=0.10):
    b1 = p1.bounds
    b2 = p2.bounds
    if (b1[0] - min_gap <= b2[2] and b1[2] + min_gap >= b2[0] and
        b1[1] - min_gap <= b2[3] and b1[3] + min_gap >= b2[1]):
        d = p1.distance(p2)
        if d < min_gap:
            pen = (min_gap - d)
            if p1.intersects(p2):
                pen += 1.0 + p1.intersection(p2).area
            return pen
    return 0.0

def optimize_layout(problem, initial_placements, target_side=214.48, min_gap=0.10, max_time=30.0, seed=42):
    random.seed(seed)
    parts_def = {p['type']: p['polygon'] for p in problem['parts']}
    inst = {i['id']: i['type'] for i in problem['instances']}
    placements = [dict(r) for r in initial_placements]
    n = len(placements)
    polys = [transform(parts_def[inst[r['id']]], r) for r in placements]

    bounds_penalties = [part_bounds_penalty(polys[i], target_side) for i in range(n)]
    pair_penalties = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            pen = pair_penalty(polys[i], polys[j], min_gap)
            pair_penalties[i][j] = pen
            pair_penalties[j][i] = pen

    total_cost = sum(bounds_penalties) * 2.0 + sum(sum(row) for row in pair_penalties) * 5.0
    best_cost = total_cost
    best_placements = [dict(r) for r in placements]

    t0 = time.time()
    steps = 0
    T = 5.0
    cooling_rate = 0.99995

    while time.time() - t0 < max_time and total_cost > 1e-6:
        steps += 1
        i = random.randrange(n)
        r = placements[i]
        old_x, old_y, old_th = r['x'], r['y'], r['theta_deg']
        old_poly = polys[i]
        old_bp = bounds_penalties[i]
        old_pp = [pair_penalties[i][j] for j in range(n)]

        move_type = random.random()
        if move_type < 0.6:
            sigma = random.choice([0.2, 1.0, 5.0, 20.0])
            r['x'] += random.gauss(0, sigma)
            r['y'] += random.gauss(0, sigma)
        elif move_type < 0.8:
            r['theta_deg'] = (r['theta_deg'] + random.choice([90, 180, 270])) % 360
        else:
            j = random.randrange(n)
            if i != j:
                r2 = placements[j]
                old_x2, old_y2, old_th2 = r2['x'], r2['y'], r2['theta_deg']
                r['x'], r['y'], r['theta_deg'], r2['x'], r2['y'], r2['theta_deg'] = (
                    old_x2, old_y2, old_th2, old_x, old_y, old_th
                )
                new_p1 = transform(parts_def[inst[r['id']]], r)
                new_p2 = transform(parts_def[inst[r2['id']]], r2)
                polys[i] = new_p1
                polys[j] = new_p2
                new_bp_i = part_bounds_penalty(new_p1, target_side)
                new_bp_j = part_bounds_penalty(new_p2, target_side)
                d_cost = (new_bp_i - old_bp + new_bp_j - bounds_penalties[j]) * 2.0
                new_pp_i = [0.0] * n
                new_pp_j = [0.0] * n
                for k in range(n):
                    if k != i:
                        new_pp_i[k] = pair_penalty(new_p1, polys[k], min_gap)
                        d_cost += (new_pp_i[k] - pair_penalties[i][k]) * 10.0
                    if k != j:
                        new_pp_j[k] = pair_penalty(new_p2, polys[k], min_gap)
                        d_cost += (new_pp_j[k] - pair_penalties[j][k]) * 10.0
                d_cost -= (new_pp_i[j] - pair_penalties[i][j]) * 10.0

                if d_cost < 0 or (T > 1e-4 and random.random() < math.exp(-d_cost / T)):
                    bounds_penalties[i] = new_bp_i
                    bounds_penalties[j] = new_bp_j
                    for k in range(n):
                        pair_penalties[i][k] = new_pp_i[k]
                        pair_penalties[k][i] = new_pp_i[k]
                        pair_penalties[j][k] = new_pp_j[k]
                        pair_penalties[k][j] = new_pp_j[k]
                    total_cost += d_cost
                    if total_cost < best_cost:
                        best_cost = total_cost
                        best_placements = [dict(x) for x in placements]
                else:
                    r['x'], r['y'], r['theta_deg'] = old_x, old_y, old_th
                    r2['x'], r2['y'], r2['theta_deg'] = old_x2, old_y2, old_th2
                    polys[i] = old_poly
                    polys[j] = transform(parts_def[inst[r2['id']]], r2)
                T *= cooling_rate
                continue

        new_p = transform(parts_def[inst[r['id']]], r)
        polys[i] = new_p
        new_bp = part_bounds_penalty(new_p, target_side)
        d_cost = (new_bp - old_bp) * 2.0
        new_pp = [0.0] * n
        for j in range(n):
            if j != i:
                pen = pair_penalty(new_p, polys[j], min_gap)
                new_pp[j] = pen
                d_cost += (pen - old_pp[j]) * 10.0

        if d_cost < 0 or (T > 1e-4 and random.random() < math.exp(-d_cost / T)):
            bounds_penalties[i] = new_bp
            for j in range(n):
                pair_penalties[i][j] = new_pp[j]
                pair_penalties[j][i] = new_pp[j]
            total_cost += d_cost
            if total_cost < best_cost:
                best_cost = total_cost
                best_placements = [dict(x) for x in placements]
        else:
            r['x'], r['y'], r['theta_deg'] = old_x, old_y, old_th
            polys[i] = old_poly

        T *= cooling_rate

    return best_placements
