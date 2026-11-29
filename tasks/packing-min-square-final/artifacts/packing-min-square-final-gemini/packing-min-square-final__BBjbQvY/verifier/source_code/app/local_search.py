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

# Rotated polygons
rot_polys = {}
for ptype, poly in parts_raw.items():
    rot_polys[ptype] = {deg: rotate(poly, deg, origin=(0, 0)) for deg in [0, 90, 180, 270]}

def make_poly(pid, x, y, deg):
    return translate(rot_polys[inst[pid]][deg], x, y)

# Let's write a fast overlap / distance checker
def check_overlaps(state, min_gap=0.1):
    # state: list of (pid, x, y, theta)
    polys = [make_poly(pid, x, y, theta) for pid, x, y, theta in state]
    n = len(polys)
    total_violation = 0.0
    min_dist = 1e9
    for i in range(n):
        b1 = polys[i].bounds
        for j in range(i + 1, n):
            b2 = polys[j].bounds
            if b1[0] - b2[2] >= min_gap or b2[0] - b1[2] >= min_gap or b1[1] - b2[3] >= min_gap or b2[1] - b1[3] >= min_gap:
                continue
            d = polys[i].distance(polys[j])
            min_dist = min(min_dist, d)
            if d < min_gap:
                total_violation += (min_gap - d)
    return polys, total_violation, min_dist

print("Checker ready.")

# In baseline, let's see which parts can be shifted:
# Baseline placements:
base_placements = {p['id']: (p['x'], p['y'], int(p['theta_deg'])) for p in base['placements']}

# What if we shift stepped-link-5 down to 126.30?
state = {pid: list(base_placements[pid]) for pid in pids}
state['stepped-link-5'][1] = 126.30

# What if we shift cable-clip-3, fork-bracket-3, cable-clip-4 left?
# fork-bracket-3 x: 161.15 -> 160.15 (move left by 1.0)
# cable-clip-3 x: 147.15 -> 146.15 (move left by 1.0)
# cable-clip-4 x: 215.30 -> 214.30 (move left by 1.0)
state['fork-bracket-3'][0] -= 1.0
state['cable-clip-3'][0] -= 1.0
state['cable-clip-4'][0] -= 1.0

# What if fork-bracket-1 is pushed deeper into cable-clip-1?
# fork-bracket-1 x: 85.0 -> 84.15
state['fork-bracket-1'][0] = 84.15
# Then stepped-link-4 can move left from 85.15 to 84.30
state['stepped-link-4'][0] = 84.30
# Then stepped-link-1 can move left from 219.30 to 218.45
state['stepped-link-1'][0] = 218.45

# fork-bracket-2 is pushed deeper into cable-clip-2:
# fork-bracket-2 x: 135.15 -> 134.30
state['fork-bracket-2'][0] = 134.30
# Then stepped-link-2 can move left:
state['stepped-link-2'][0] = 134.45

curr_list = [(pid, state[pid][0], state[pid][1], state[pid][2]) for pid in pids]
polys, viol, min_d = check_overlaps(curr_list)
min_x = min(p.bounds[0] for p in polys)
max_x = max(p.bounds[2] for p in polys)
min_y = min(p.bounds[1] for p in polys)
max_y = max(p.bounds[3] for p in polys)
print(f"Shifted test: viol={viol:.4f}, min_d={min_d:.4f}, side={max(max_x-min_x, max_y-min_y):.4f}")
print(f"X span: {max_x-min_x:.4f}, Y span: {max_y-min_y:.4f}")
