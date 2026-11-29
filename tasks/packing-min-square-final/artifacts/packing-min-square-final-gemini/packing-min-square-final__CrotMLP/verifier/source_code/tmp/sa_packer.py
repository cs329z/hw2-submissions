import json
import math
import random
import time
from shapely.geometry import Polygon, box
from shapely.affinity import rotate, translate
from geometry import transform, verify
from variant_check import score

problem = json.load(open('/app/problem.json'))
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

# Baseline starting point
baseline = json.load(open('/app/baseline.json'))

def get_state_from_plan(plan):
    state = {}
    for p in plan['placements']:
        state[p['id']] = {'x': p['x'], 'y': p['y'], 'theta_deg': float(p['theta_deg'])}
    return state

def evaluate(state, problem):
    plan = {'placements': [{'id': k, 'x': v['x'], 'y': v['y'], 'theta_deg': v['theta_deg']} for k, v in state.items()]}
    # Calculate side
    polys = []
    for k, v in state.items():
        base_poly = part_polys[k][int(round(v['theta_deg'])) % 360]
        polys.append(translate(base_poly, v['x'], v['y']))
    min_x = min(p.bounds[0] for p in polys)
    max_x = max(p.bounds[2] for p in polys)
    min_y = min(p.bounds[1] for p in polys)
    max_y = max(p.bounds[3] for p in polys)
    side = max(max_x - min_x, max_y - min_y)
    
    # Check violations
    violations = 0.0
    for i in range(len(polys)):
        for j in range(i+1, len(polys)):
            d = polys[i].distance(polys[j])
            if d < 0.1:
                # Penalty proportional to overlap / insufficient gap
                violations += (0.1 - d)
    return side, violations, plan

init_state = get_state_from_plan(baseline)
side, viol, _ = evaluate(init_state, problem)
print(f"Initial: side={side:.4f}, violations={viol:.4f}")
