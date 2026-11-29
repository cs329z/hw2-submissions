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
    return {'placements': [{'id': k, 'x': round(v[0], 4), 'y': round(v[1], 4), 'theta_deg': v[2]} for k, v in state.items()]}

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
# Normalize baseline
polys, side, viol, min_gap = calc_all(current_state)
min_x = min(p.bounds[0] for p in polys)
min_y = min(p.bounds[1] for p in polys)
for pid in instances:
    current_state[pid][0] -= min_x
    current_state[pid][1] -= min_y

best_valid_state = {k: list(v) for k, v in current_state.items()}
best_valid_side = 219.3

def energy(polys, target):
    # We want all polys to fit inside [0, target] x [0, target]
    # with distance >= 0.1
    b_pen = 0.0
    for p in polys:
        bx0, by0, bx1, by1 = p.bounds
        if bx0 < 0: b_pen += (0 - bx0)**2
        if by0 < 0: b_pen += (0 - by0)**2
        if bx1 > target: b_pen += (bx1 - target)**2
        if by1 > target: b_pen += (by1 - target)**2
        
    min_x = min(p.bounds[0] for p in polys)
    max_x = max(p.bounds[2] for p in polys)
    min_y = min(p.bounds[1] for p in polys)
    max_y = max(p.bounds[3] for p in polys)
    side = max(max_x - min_x, max_y - min_y)
    
    viol = 0.0
    for i in range(12):
        for j in range(i+1, 12):
            d = polys[i].distance(polys[j])
            if d < 0.1:
                viol += (0.1 - d)**2
                
    return side + 10.0 * b_pen + 1000.0 * viol, side, viol

# Anneal towards 214.5
target = 218.0
t0 = time.time()
print("Starting anneal...")
for step in range(100000):
    if step % 5000 == 0:
        print(f"Step {step}: target={target:.2f}, best_valid_side={best_valid_side:.4f}, elapsed={time.time()-t0:.1f}s")
        if target > 214.0:
            target -= 0.5
            
    pid = random.choice(instances)
    idx = instances.index(pid)
    old_val = list(current_state[pid])
    
    # Gaussian step
    scale = 1.0 if random.random() < 0.8 else 5.0
    current_state[pid][0] += random.gauss(0, scale)
    current_state[pid][1] += random.gauss(0, scale)
    
    new_poly = translate(part_polys[pid][int(current_state[pid][2]) % 360], current_state[pid][0], current_state[pid][1])
    old_poly = polys[idx]
    
    old_e, _, _ = energy(polys, target)
    polys[idx] = new_poly
    new_e, new_side, new_viol = energy(polys, target)
    
    if new_viol == 0:
        # Check actual side
        if new_side < best_valid_side:
            best_valid_side = new_side
            best_valid_state = {k: list(v) for k, v in current_state.items()}
            print(f"*** NEW BEST VALID SIDE: {best_valid_side:.4f} ***")
            if best_valid_side <= 214.5:
                print("TARGET ACHIEVED!")
                break
                
    T = max(0.01, 2.0 * (1 - step / 100000))
    if new_e < old_e or random.random() < math.exp((old_e - new_e) / T):
        # accept
        pass
    else:
        # reject
        current_state[pid] = old_val
        polys[idx] = old_poly

