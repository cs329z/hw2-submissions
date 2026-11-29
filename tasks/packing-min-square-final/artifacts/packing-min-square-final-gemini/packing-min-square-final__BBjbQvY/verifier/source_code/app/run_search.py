import json
import math
import random
import time
import copy
from shapely.geometry import Polygon
from shapely.affinity import rotate, translate
from geometry import transform, verify
from variant_check import score

with open('problem.json') as f: prob = json.load(f)
with open('baseline.json') as f: base = json.load(f)

parts_raw = {p['type']: Polygon(p['polygon']) for p in prob['parts']}
inst = {i['id']: i['type'] for i in prob['instances']}
pids = [i['id'] for i in prob['instances']]

rot_polys = {}
for ptype, poly in parts_raw.items():
    rot_polys[ptype] = {deg: rotate(poly, deg, origin=(0, 0)) for deg in [0, 90, 180, 270]}

def make_poly(pid, x, y, deg):
    return translate(rot_polys[inst[pid]][deg], x, y)

# Initial state from baseline
state = {p['id']: [p['x'], p['y'], int(p['theta_deg'])] for p in base['placements']}

# Shift sl5 down
state['stepped-link-5'][1] = 126.30

# Also push pair 1 deeper
state['fork-bracket-1'][0] = 84.15
state['stepped-link-4'][0] = 84.30
state['stepped-link-1'][0] = 218.45

# Push pair 2 deeper
state['fork-bracket-2'][0] = 134.30
state['stepped-link-2'][0] = 134.45

# Push middle left
state['fork-bracket-3'][0] -= 1.0
state['cable-clip-3'][0] -= 1.0
state['cable-clip-4'][0] -= 1.0

def eval_state(s):
    polys = [make_poly(pid, s[pid][0], s[pid][1], s[pid][2]) for pid in pids]
    min_x = min(p.bounds[0] for p in polys)
    max_x = max(p.bounds[2] for p in polys)
    min_y = min(p.bounds[1] for p in polys)
    max_y = max(p.bounds[3] for p in polys)
    side = max(max_x - min_x, max_y - min_y)
    
    n = len(polys)
    overlap = 0.0
    min_d = 1e9
    for i in range(n):
        bi = polys[i].bounds
        for j in range(i + 1, n):
            bj = polys[j].bounds
            dx = max(0.0, bi[0] - bj[2], bj[0] - bi[2])
            dy = max(0.0, bi[1] - bj[3], bj[1] - bi[3])
            if dx >= 0.1 or dy >= 0.1:
                continue
            d = polys[i].distance(polys[j])
            min_d = min(min_d, d)
            if d < 0.1:
                overlap += (0.1 - d)
    return side, min_d, overlap

side, min_d, ov = eval_state(state)
print(f"Start: side={side:.4f}, min_d={min_d:.4f}, ov={ov:.4f}")
