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

# Start from baseline
baseline = json.load(open('/app/baseline.json'))
state = {p['id']: [float(p['x']), float(p['y']), float(p['theta_deg'])] for p in baseline['placements']}
# Shift sl5 down
state['stepped-link-5'][1] -= 5.0

polys = [translate(part_polys[pid][int(state[pid][2]) % 360], state[pid][0], state[pid][1]) for pid in instances]

def check_all(s):
    ps = [translate(part_polys[pid][int(s[pid][2]) % 360], s[pid][0], s[pid][1]) for pid in instances]
    min_x = min(p.bounds[0] for p in ps)
    max_x = max(p.bounds[2] for p in ps)
    min_y = min(p.bounds[1] for p in ps)
    max_y = max(p.bounds[3] for p in ps)
    side = max(max_x - min_x, max_y - min_y)
    
    min_g = min(ps[i].distance(ps[j]) for i in range(12) for j in range(i+1, 12))
    return side, min_g, ps

best_side, min_g, _ = check_all(state)
print(f"Initial: side={best_side:.4f}, min_g={min_g:.4f}")

# Coordinate descent: try moving each part along -x, +x, -y, +y
step_sizes = [1.0, 0.5, 0.2, 0.1, 0.05, 0.02, 0.01]

best_state = {k: list(v) for k, v in state.items()}

for step_size in step_sizes:
    for loop in range(20):
        improved = False
        for pid in instances:
            idx = instances.index(pid)
            for dx, dy in [(-step_size, 0), (step_size, 0), (0, -step_size), (0, step_size)]:
                state[pid][0] += dx
                state[pid][1] += dy
                side, g, _ = check_all(state)
                if g >= 0.10001 and side < best_side - 1e-5:
                    best_side = side
                    best_state = {k: list(v) for k, v in state.items()}
                    improved = True
                    print(f"step_size {step_size}: new best_side = {best_side:.4f}")
                else:
                    state[pid][0] -= dx
                    state[pid][1] -= dy
        if not improved:
            break

print(f"Final best_side: {best_side:.4f}")
plan = {'placements': [{'id': k, 'x': round(v[0], 4), 'y': round(v[1], 4), 'theta_deg': v[2]} for k, v in best_state.items()]}
s = score(problem, plan)
print(s)
if s['valid'] and s['reward'] > 0:
    json.dump(plan, open('/tmp/candidate_plan.json', 'w'), indent=2)
