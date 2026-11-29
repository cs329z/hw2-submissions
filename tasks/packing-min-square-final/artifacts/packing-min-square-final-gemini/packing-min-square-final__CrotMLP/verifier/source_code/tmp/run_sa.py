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

baseline = json.load(open('/app/baseline.json'))

def get_state(plan):
    return {p['id']: [float(p['x']), float(p['y']), float(p['theta_deg'])] for p in plan['placements']}

def make_plan(state):
    return {'placements': [{'id': k, 'x': v[0], 'y': v[1], 'theta_deg': v[2]} for k, v in state.items()]}

def calc_all(state):
    polys = [translate(part_polys[pid][int(state[pid][2]) % 360], state[pid][0], state[pid][1]) for pid in instances]
    min_x = min(p.bounds[0] for p in polys)
    max_x = max(p.bounds[2] for p in polys)
    min_y = min(p.bounds[1] for p in polys)
    max_y = max(p.bounds[3] for p in polys)
    side = max(max_x - min_x, max_y - min_y)
    
    viol = 0.0
    min_gap = 1e9
    for i in range(12):
        for j in range(i+1, 12):
            d = polys[i].distance(polys[j])
            if d < min_gap:
                min_gap = d
            if d < 0.1:
                viol += (0.1 - d)
    return polys, side, viol, min_gap

current_state = get_state(baseline)
best_valid_state = None
best_valid_side = 219.31

# First normalize baseline
polys, side, viol, min_gap = calc_all(current_state)
min_x = min(p.bounds[0] for p in polys)
min_y = min(p.bounds[1] for p in polys)
for pid in instances:
    current_state[pid][0] -= min_x
    current_state[pid][1] -= min_y

polys, current_side, current_viol, min_gap = calc_all(current_state)
if current_viol == 0:
    best_valid_state = {k: list(v) for k, v in current_state.items()}
    best_valid_side = current_side

print(f"Starting SA. Initial side: {current_side:.4f}, min_gap: {min_gap:.4f}")

# Target side to push towards
target_box = 214.5
weight_viol = 5000.0
weight_bound = 500.0

def energy(state, polys, max_limit):
    min_x = min(p.bounds[0] for p in polys)
    max_x = max(p.bounds[2] for p in polys)
    min_y = min(p.bounds[1] for p in polys)
    max_y = max(p.bounds[3] for p in polys)
    side = max(max_x - min_x, max_y - min_y)
    
    # Boundary penalty if outside [0, max_limit]
    b_pen = 0.0
    for p in polys:
        bx0, by0, bx1, by1 = p.bounds
        if bx0 < 0: b_pen += (0 - bx0)
        if by0 < 0: b_pen += (0 - by0)
        if bx1 > max_limit: b_pen += (bx1 - max_limit)
        if by1 > max_limit: b_pen += (by1 - max_limit)
        
    viol = 0.0
    min_g = 1e9
    for i in range(12):
        for j in range(i+1, 12):
            d = polys[i].distance(polys[j])
            if d < min_g:
                min_g = d
            if d < 0.1:
                viol += (0.1 - d)
                
    e = side + weight_bound * b_pen + weight_viol * viol
    return e, side, viol, min_g

# Guided compression: slowly reduce max_limit from 219.3 down to 214.0
limit = 219.3
for step in range(50000):
    if step % 2000 == 0 and limit > 214.0:
        limit -= 0.2
        print(f"Step {step}: limit={limit:.2f}, best_valid_side={best_valid_side:.4f}")
        
    # Pick a random part and small perturbation
    pid = random.choice(instances)
    idx = instances.index(pid)
    
    # Propose change
    old_val = list(current_state[pid])
    
    # 95% translate, 5% rotate (or keep rotation)
    r = random.random()
    if r < 0.98:
        dx = random.gauss(0, 0.5)
        dy = random.gauss(0, 0.5)
        current_state[pid][0] += dx
        current_state[pid][1] += dy
    else:
        # maybe rotate by 90
        current_state[pid][2] = (current_state[pid][2] + 90 * random.choice([1, 2, 3])) % 360
        
    # Recompute poly for pid
    new_poly = translate(part_polys[pid][int(current_state[pid][2]) % 360], current_state[pid][0], current_state[pid][1])
    old_poly = polys[idx]
    polys[idx] = new_poly
    
    new_e, new_side, new_viol, min_g = energy(current_state, polys, limit)
    
    # If new_viol == 0 and valid:
    if new_viol == 0:
        if new_side < best_valid_side:
            best_valid_side = new_side
            best_valid_state = {k: list(v) for k, v in current_state.items()}
            print(f"--> NEW BEST VALID SIDE: {best_valid_side:.4f} (limit={limit:.2f})")
            if best_valid_side <= 214.5:
                print("GOAL REACHED!")
                break
                
    # Acceptance
    # Metropolis criterion with T
    T = max(0.01, 1.0 * (1 - step / 50000))
    # current energy
    polys[idx] = old_poly
    old_e, _, _, _ = energy(current_state, polys, limit)
    
    if new_e < old_e or random.random() < math.exp((old_e - new_e) / T):
        # Accept
        polys[idx] = new_poly
    else:
        # Reject
        current_state[pid] = old_val
        polys[idx] = old_poly

print(f"Finished. Best valid side: {best_valid_side:.4f}")
if best_valid_state:
    plan = make_plan(best_valid_state)
    res = score(problem, plan)
    print("Score of best valid:", res)
    if res['valid'] and res['reward'] > 0:
        json.dump(plan, open('/tmp/candidate_plan.json', 'w'), indent=2)
