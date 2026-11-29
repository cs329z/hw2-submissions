import json
import math
import random
import time
from shapely.geometry import Polygon
from shapely.affinity import rotate, translate
from geometry import transform, verify
from variant_check import score

with open('problem.json') as f: prob = json.load(f)
with open('baseline.json') as f: base = json.load(f)

parts_raw = {p['type']: Polygon(p['polygon']) for p in prob['parts']}
inst = {i['id']: i['type'] for i in prob['instances']}

polys_rot = {}
for ptype, poly in parts_raw.items():
    polys_rot[ptype] = {ang: rotate(poly, ang, origin=(0, 0)) for ang in [0, 90, 180, 270]}

def make_poly(pid, x, y, theta):
    ptype = inst[pid]
    return translate(polys_rot[ptype][theta], x, y)

# Let's test evaluate on baseline
current = {p['id']: (p['x'], p['y'], int(p['theta_deg'])) for p in base['placements']}

def eval_state(state, target_side=214.5, min_gap=0.1):
    polys = {pid: make_poly(pid, p[0], p[1], p[2]) for pid, p in state.items()}
    pids = list(state.keys())
    n = len(pids)
    
    min_x = min(polys[pid].bounds[0] for pid in pids)
    max_x = max(polys[pid].bounds[2] for pid in pids)
    min_y = min(polys[pid].bounds[1] for pid in pids)
    max_y = max(polys[pid].bounds[3] for pid in pids)
    side = max(max_x - min_x, max_y - min_y)
    
    overlap_penalty = 0.0
    min_d = 1e9
    for i in range(n):
        p1 = polys[pids[i]]
        b1 = p1.bounds
        for j in range(i + 1, n):
            p2 = polys[pids[j]]
            b2 = p2.bounds
            dx = max(0.0, b1[0] - b2[2], b2[0] - b1[2])
            dy = max(0.0, b1[1] - b2[3], b2[1] - b1[3])
            if dx >= min_gap or dy >= min_gap:
                d = max(dx, dy) # lower bound
                if d > min_gap:
                    d_exact = p1.distance(p2)
                    min_d = min(min_d, d_exact)
                    continue
            d = p1.distance(p2)
            min_d = min(min_d, d)
            if d < min_gap:
                overlap_penalty += (min_gap - d)
                
    return side, min_d, overlap_penalty

side, min_d, pen = eval_state(current)
print(f"Baseline: side={side:.3f}, min_d={min_d:.3f}, pen={pen:.3f}")
