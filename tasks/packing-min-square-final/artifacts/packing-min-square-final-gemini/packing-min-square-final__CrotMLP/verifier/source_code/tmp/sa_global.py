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

plan = json.load(open('/app/plan.json'))

best_side = 218.35
best_plan = plan

print("Starting SA...")
t_end = time.time() + 15
steps = 0

state = {p['id']: [float(p['x']), float(p['y']), float(p['theta_deg'])] for p in plan['placements']}
polys = [translate(part_polys[pid][int(state[pid][2]) % 360], state[pid][0], state[pid][1]) for pid in instances]

while time.time() < t_end:
    steps += 1
    pid = random.choice(instances)
    idx = instances.index(pid)
    
    old_x, old_y, old_deg = state[pid]
    
    # Try nudge
    dx = random.gauss(0, 0.2)
    dy = random.gauss(0, 0.2)
    state[pid][0] += dx
    state[pid][1] += dy
    
    new_poly = translate(part_polys[pid][int(old_deg) % 360], state[pid][0], state[pid][1])
    
    valid = True
    for j in range(12):
        if j != idx and new_poly.distance(polys[j]) < 0.1:
            valid = False
            break
            
    if valid:
        old_poly = polys[idx]
        polys[idx] = new_poly
        min_x = min(p.bounds[0] for p in polys)
        max_x = max(p.bounds[2] for p in polys)
        min_y = min(p.bounds[1] for p in polys)
        max_y = max(p.bounds[3] for p in polys)
        side = max(max_x - min_x, max_y - min_y)
        
        if side < best_side:
            best_side = side
            best_plan = {'placements': [{'id': k, 'x': round(v[0], 4), 'y': round(v[1], 4), 'theta_deg': v[2]} for k, v in state.items()]}
            print(f"Step {steps}: side = {best_side:.4f}")
        elif side > best_side + 0.05:
            state[pid][0] = old_x
            state[pid][1] = old_y
            polys[idx] = old_poly
    else:
        state[pid][0] = old_x
        state[pid][1] = old_y

print(f"Done. Best side: {best_side:.4f}")
s = score(problem, best_plan)
print(s)
if s['valid'] and s['reward'] > 0:
    json.dump(best_plan, open('/app/plan.json', 'w'), indent=2)
