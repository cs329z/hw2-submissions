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

part_polys = {}
for pid in instances:
    ptype = types[pid]
    raw = raw_parts[ptype]
    part_polys[pid] = {}
    for deg in [0, 90, 180, 270]:
        part_polys[pid][deg] = rotate(raw, deg, origin=(0, 0))

baseline = json.load(open('/app/plan.json'))

def get_state(plan):
    return {p['id']: [float(p['x']), float(p['y']), float(p['theta_deg'])] for p in plan['placements']}

def make_plan(state):
    return {'placements': [{'id': k, 'x': round(v[0], 4), 'y': round(v[1], 4), 'theta_deg': v[2]} for k, v in state.items()]}

current_state = get_state(baseline)
polys = [translate(part_polys[pid][int(current_state[pid][2]) % 360], current_state[pid][0], current_state[pid][1]) for pid in instances]

# Baseline current side
min_x = min(p.bounds[0] for p in polys)
max_x = max(p.bounds[2] for p in polys)
min_y = min(p.bounds[1] for p in polys)
max_y = max(p.bounds[3] for p in polys)
best_side = max(max_x - min_x, max_y - min_y)
print(f"Current side: {best_side:.4f}")

# Let's run a fast loop for 10 seconds
t_end = time.time() + 10.0
steps = 0
improved = 0

while time.time() < t_end:
    steps += 1
    pid = random.choice(instances)
    idx = instances.index(pid)
    old_x, old_y, old_deg = current_state[pid]
    
    # Try a small random nudge
    dx = random.uniform(-0.5, 0.5)
    dy = random.uniform(-0.5, 0.5)
    
    current_state[pid][0] += dx
    current_state[pid][1] += dy
    new_poly = translate(part_polys[pid][int(old_deg) % 360], current_state[pid][0], current_state[pid][1])
    
    # Check pairwise distance with other 11 polys
    valid = True
    for j in range(12):
        if j != idx and new_poly.distance(polys[j]) < 0.1:
            valid = False
            break
            
    if valid:
        # Check new side
        old_poly = polys[idx]
        polys[idx] = new_poly
        min_x = min(p.bounds[0] for p in polys)
        max_x = max(p.bounds[2] for p in polys)
        min_y = min(p.bounds[1] for p in polys)
        max_y = max(p.bounds[3] for p in polys)
        new_side = max(max_x - min_x, max_y - min_y)
        
        if new_side < best_side:
            best_side = new_side
            improved += 1
            print(f"Step {steps}: new best side = {best_side:.4f}")
        elif new_side > best_side + 0.1: # slight tolerance to allow drift
            # revert
            current_state[pid][0] = old_x
            current_state[pid][1] = old_y
            polys[idx] = old_poly
    else:
        current_state[pid][0] = old_x
        current_state[pid][1] = old_y

print(f"Done {steps} steps. Best side: {best_side:.4f}")
plan = make_plan(current_state)
s = score(problem, plan)
print(s)
if s['valid'] and s['reward'] > 0:
    json.dump(plan, open('/app/plan.json', 'w'), indent=2)
