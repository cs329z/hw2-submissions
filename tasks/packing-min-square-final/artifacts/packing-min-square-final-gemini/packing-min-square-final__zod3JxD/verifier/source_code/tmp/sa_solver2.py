import sys; sys.path.insert(0, '/app')
import json, copy, math, random, time
from geometry import transform
from shapely.affinity import translate
from variant_check import score

problem = json.load(open('/app/problem.json'))
baseline = json.load(open('/app/baseline.json'))
instances = {r['id']: r['type'] for r in problem['instances']}
parts = {p['type']: p['polygon'] for p in problem['parts']}

# Precompute base polygons at rot 0, 90, 180, 270
base_polys = {}
for p_type, poly in parts.items():
    base_polys[p_type] = {}
    for rot in [0, 90, 180, 270]:
        base_polys[p_type][rot] = transform(poly, {'x': 0, 'y': 0, 'theta_deg': rot})

def eval_placements(placements):
    polys = []
    for r in placements:
        bp = base_polys[instances[r['id']]][int(r['theta_deg']) % 360]
        polys.append(translate(bp, r['x'], r['y']))
    
    min_x = min(p.bounds[0] for p in polys)
    max_x = max(p.bounds[2] for p in polys)
    min_y = min(p.bounds[1] for p in polys)
    max_y = max(p.bounds[3] for p in polys)
    side = max(max_x - min_x, max_y - min_y)
    
    violation = 0.0
    min_gap = 1e9
    for i in range(len(polys)):
        pi = polys[i]
        for j in range(i + 1, len(polys)):
            pj = polys[j]
            d = pi.distance(pj)
            if d < min_gap:
                min_gap = d
            if d < 0.1:
                violation += (0.1 - d)
    return side, violation, min_gap

current = copy.deepcopy(baseline['placements'])
best_valid = copy.deepcopy(current)
best_valid_side, _, _ = eval_placements(best_valid)
print(f"Starting valid side: {best_valid_side:.4f}")

# Simulated annealing / random search
# We want to minimize: side + weight * violation
# If violation == 0 and side < best_valid_side: save as best_valid!
weight = 1000.0

current_side, current_viol, _ = eval_placements(current)
current_cost = current_side + weight * current_viol

T = 1.0
t_start = time.time()
iterations = 0

while time.time() - t_start < 10: # run for 30 seconds
    iterations += 1
    # pick a part
    idx = random.randint(0, len(current) - 1)
    old_x = current[idx]['x']
    old_y = current[idx]['y']
    
    # perturbation: sometimes small (0.01-0.2), sometimes medium (0.5-2.0)
    step_type = random.random()
    if step_type < 0.7:
        dx = random.gauss(0, 0.1)
        dy = random.gauss(0, 0.1)
    elif step_type < 0.95:
        dx = random.gauss(0, 0.5)
        dy = random.gauss(0, 0.5)
    else:
        dx = random.gauss(0, 2.0)
        dy = random.gauss(0, 2.0)
    
    current[idx]['x'] += dx
    current[idx]['y'] += dy
    
    side, viol, min_gap = eval_placements(current)
    cost = side + weight * viol
    
    delta = cost - current_cost
    if delta < 0 or (T > 0 and random.random() < math.exp(-delta / max(T, 1e-6))):
        current_cost = cost
        current_side = side
        current_viol = viol
        if viol == 0 and min_gap >= 0.1 - 1e-7:
            if side < best_valid_side:
                best_valid_side = side
                best_valid = copy.deepcopy(current)
                print(f"[{time.time()-t_start:.1f}s] New best valid: side={side:.4f}, min_gap={min_gap:.4f}")
    else:
        current[idx]['x'] = old_x
        current[idx]['y'] = old_y

    # Decay temperature
    T = 1.0 * (1.0 - (time.time() - t_start) / 30.0)

print(f"Completed {iterations} iterations. Best valid side: {best_valid_side:.4f}")
