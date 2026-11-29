import sys; sys.path.append('/app')
import json
import math
import random
import time
from shapely.geometry import Polygon
from shapely.affinity import rotate, translate
from geometry import transform
from variant_check import score

problem = json.load(open('/app/problem.json'))
raw_parts = {p['type']: Polygon(p['polygon']) for p in problem['parts']}
instances = [inst['id'] for inst in problem['instances']]
types = {inst['id']: inst['type'] for inst in problem['instances']}

# Pre-rotate polygons for angles 0, 90, 180, 270
part_polys = {}
for pid in instances:
    ptype = types[pid]
    raw = raw_parts[ptype]
    part_polys[pid] = {}
    for deg in [0, 90, 180, 270]:
        part_polys[pid][deg] = rotate(raw, deg, origin=(0, 0))

baseline = json.load(open('/app/baseline.json'))

def get_state(plan):
    return {p['id']: [p['x'], p['y'], float(p['theta_deg'])] for p in plan['placements']}

def make_plan(state):
    return {'placements': [{'id': k, 'x': v[0], 'y': v[1], 'theta_deg': v[2]} for k, v in state.items()]}

def evaluate_fast(state):
    # Returns max_span, total_overlap
    polys = []
    for pid in instances:
        x, y, deg = state[pid]
        p = translate(part_polys[pid][int(deg) % 360], x, y)
        polys.append(p)
    
    min_x = min(p.bounds[0] for p in polys)
    max_x = max(p.bounds[2] for p in polys)
    min_y = min(p.bounds[1] for p in polys)
    max_y = max(p.bounds[3] for p in polys)
    side = max(max_x - min_x, max_y - min_y)
    
    # Pairwise violations
    viol = 0.0
    min_d = 1e9
    for i in range(len(polys)):
        for j in range(i+1, len(polys)):
            d = polys[i].distance(polys[j])
            if d < min_d:
                min_d = d
            if d < 0.1:
                # penalty
                viol += (0.1 - d) ** 2
    return side, viol, min_d

state = get_state(baseline)
side, viol, min_d = evaluate_fast(state)
print(f"Initial: side={side:.4f}, viol={viol:.6f}, min_d={min_d:.4f}")
