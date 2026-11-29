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
print(f"Initial: cost={curr_cost:.2f}, side={curr_side:.4f}, min_d={curr_mind:.4f}, ov={curr_ov:.4f}")

# Simulated Annealing
best_state = copy.deepcopy(current_state)
best_side = curr_side

T = 5.0
T_min = 0.001
alpha = 0.9995

# Run for 2 minutes or until full credit
t0 = time.time()
steps = 0
found_solution = False

while time.time() - t0 < 60:
    steps += 1
    # Pick a part to perturb
    pid = random.choice(pids)
    old_val = list(current_state[pid])
    
    # Move types:
    # 1: small translation (-2 to +2 mm)
    # 2: medium translation (-10 to +10 mm)
    # 3: rotation (change theta_deg by 90)
    r = random.random()
    if r < 0.7:
        current_state[pid][0] += random.gauss(0, 0.5)
        current_state[pid][1] += random.gauss(0, 0.5)
    elif r < 0.9:
        current_state[pid][0] += random.gauss(0, 2.0)
        current_state[pid][1] += random.gauss(0, 2.0)
    else:
        current_state[pid][2] = (current_state[pid][2] + random.choice([90, 180, 270])) % 360
        
    new_cost, new_side, new_mind, new_ov = evaluate(current_state)
    delta = new_cost - curr_cost
    
    if delta < 0 or random.random() < math.exp(-delta / max(T, 1e-6)):
        curr_cost = new_cost
        curr_side = new_side
        curr_ov = new_ov
        if new_ov == 0 and new_side < best_side:
            best_side = new_side
            best_state = copy.deepcopy(current_state)
            print(f"Step {steps} ({time.time()-t0:.1f}s): NEW BEST VALID side={best_side:.4f}, min_d={new_mind:.4f}")
            if best_side <= 214.5:
                print("TARGET ACHIEVED!")
                found_solution = True
                break
    else:
        current_state[pid] = old_val
        
    T = max(T_min, T * alpha)
    if steps % 1000 == 0:
        print(f"Step {steps}: T={T:.4f}, curr_cost={curr_cost:.2f}, curr_side={curr_side:.4f}, ov={curr_ov:.4f}")

print(f"Finished search after {steps} steps.")
