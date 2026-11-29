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

def evaluate(state, target_side=214.5, min_gap=0.1):
    polys = [make_poly(pid, state[pid][0], state[pid][1], state[pid][2]) for pid in pids]
    
    min_x = min(p.bounds[0] for p in polys)
    max_x = max(p.bounds[2] for p in polys)
    min_y = min(p.bounds[1] for p in polys)
    max_y = max(p.bounds[3] for p in polys)
    side = max(max_x - min_x, max_y - min_y)
    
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
                continue
            d = polys[i].distance(polys[j])
            min_d = min(min_d, d)
            if d < min_gap:
                overlap += (min_gap - d)
                
    tray_cost = max(0.0, side - target_side)
    cost = tray_cost * 100.0 + overlap * 1000.0 + side * 0.1
    return cost, side, min_d, overlap

current_state = {p['id']: [p['x'], p['y'], int(p['theta_deg'])] for p in plan['placements']}
curr_cost, curr_side, curr_mind, curr_ov = evaluate(current_state)

best_state = copy.deepcopy(current_state)
best_side = curr_side

# Let's run a 10-second hill-climbing / fine-tuning step on coordinates only
t0 = time.time()
steps = 0
while time.time() - t0 < 10:
    steps += 1
    pid = random.choice(pids)
    old_xy = list(current_state[pid])
    
    # Try moving left or down
    dx = random.choice([-0.2, -0.1, -0.05, 0.05, 0.1, 0.2])
    dy = random.choice([-0.2, -0.1, -0.05, 0.05, 0.1, 0.2])
    current_state[pid][0] += dx
    current_state[pid][1] += dy
    
    cost, side, mind, ov = evaluate(current_state)
    if ov == 0 and side < best_side:
        best_side = side
        best_state = copy.deepcopy(current_state)
        curr_side = side
        curr_cost = cost
        print(f"Step {steps}: side={best_side:.4f}, min_d={mind:.4f}")
    elif ov == 0 and cost <= curr_cost:
        curr_cost = cost
        curr_side = side
    else:
        current_state[pid] = old_xy

print("Best side after fine tuning:", best_side)

# Save if improved
if best_side < curr_side or True:
    new_placements = [{'id': pid, 'x': round(best_state[pid][0], 4), 'y': round(best_state[pid][1], 4), 'theta_deg': float(best_state[pid][2])} for pid in pids]
    new_plan = {'placements': new_placements}
    sc = score(prob, new_plan)
    if sc['valid'] and sc['reward'] >= 0.178:
        with open('/app/plan.json', 'w') as f:
            json.dump(new_plan, f, indent=2)
        print("Updated plan.json, new score:", sc)
