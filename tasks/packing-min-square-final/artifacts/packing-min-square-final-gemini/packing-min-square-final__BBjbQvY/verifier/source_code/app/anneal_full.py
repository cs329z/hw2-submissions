import json
import math
import random
import time
import copy
from shapely.geometry import Polygon
from shapely.affinity import rotate, translate
from variant_check import score

with open('problem.json') as f: prob = json.load(f)
with open('plan.json') as f: plan = json.load(f)

parts_raw = {p['type']: Polygon(p['polygon']) for p in prob['parts']}
inst = {i['id']: i['type'] for i in prob['instances']}
pids = [i['id'] for i in prob['instances']]

rot_polys = {}
for ptype, poly in parts_raw.items():
    rot_polys[ptype] = {deg: rotate(poly, deg, origin=(0, 0)) for deg in [0, 90, 180, 270]}

def make_poly(pid, x, y, deg):
    return translate(rot_polys[inst[pid]][deg], x, y)

# Fast cost function
def cost_func(state, target_side=214.5, min_gap=0.1):
    polys = [make_poly(pid, state[pid][0], state[pid][1], state[pid][2]) for pid in pids]
    
    min_x = min(p.bounds[0] for p in polys)
    max_x = max(p.bounds[2] for p in polys)
    min_y = min(p.bounds[1] for p in polys)
    max_y = max(p.bounds[3] for p in polys)
    span_x = max_x - min_x
    span_y = max_y - min_y
    side = max(span_x, span_y)
    
    n = len(polys)
    overlap = 0.0
    min_d = 1e9
    for i in range(n):
        b1 = polys[i].bounds
        for j in range(i + 1, n):
            b2 = polys[j].bounds
            dx = max(0.0, b1[0] - b2[2], b2[0] - b1[2])
            dy = max(0.0, b1[1] - b2[3], b2[1] - b1[3])
            if dx >= min_gap or dy >= min_gap:
                d = max(dx, dy)
                if d > min_gap:
                    continue
            d = polys[i].distance(polys[j])
            min_d = min(min_d, d)
            if d < min_gap:
                overlap += (min_gap - d)
                
    # We want side <= 214.5 and overlap == 0
    # Cost formula:
    tray_cost = max(0.0, side - target_side)
    # If side <= 214.5, tray_cost is 0, but we can also minimize side further
    total_cost = tray_cost * 100.0 + overlap * 500.0 + side * 0.1
    return total_cost, side, min_d, overlap

print("Cost function ready.")
