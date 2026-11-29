import json
import math
import random
import time
import copy
from shapely.geometry import Polygon, box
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

# Fast collision checker using Shapely
def evaluate(state, target=214.5, min_gap=0.1):
    polys = [make_poly(pid, state[pid][0], state[pid][1], state[pid][2]) for pid in pids]
    
    # Calculate bounding box
    min_x = min(p.bounds[0] for p in polys)
    max_x = max(p.bounds[2] for p in polys)
    min_y = min(p.bounds[1] for p in polys)
    max_y = max(p.bounds[3] for p in polys)
    side = max(max_x - min_x, max_y - min_y)
    
    # Clearance violations
    n = len(polys)
    overlap = 0.0
    min_d = 1e9
    for i in range(n):
        bi = polys[i].bounds
        for j in range(i + 1, n):
            bj = polys[j].bounds
            dx = max(0.0, bi[0] - bj[2], bj[0] - bi[2])
            dy = max(0.0, bi[1] - bj[3], bj[1] - bi[3])
            if dx >= min_gap or dy >= min_gap:
                d = max(dx, dy)
                if d > min_gap:
                    continue
            d = polys[i].distance(polys[j])
            min_d = min(min_d, d)
            if d < min_gap:
                overlap += (min_gap - d)
                
    return side, min_d, overlap

print("Engine ready.")
