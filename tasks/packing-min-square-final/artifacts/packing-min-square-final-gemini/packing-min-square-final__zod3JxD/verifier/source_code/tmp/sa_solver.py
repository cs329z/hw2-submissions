import sys; sys.path.insert(0, '/app')
import json, copy, math, random, time
from geometry import transform
from shapely.geometry import Polygon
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

def eval_candidate(placements):
    polys = []
    for r in placements:
        # translate precomputed poly
        bp = base_polys[instances[r['id']]][int(r['theta_deg']) % 360]
        from shapely.affinity import translate
        polys.append(translate(bp, r['x'], r['y']))
    
    # check min gap
    min_x = min(p.bounds[0] for p in polys)
    max_x = max(p.bounds[2] for p in polys)
    min_y = min(p.bounds[1] for p in polys)
    max_y = max(p.bounds[3] for p in polys)
    side = max(max_x - min_x, max_y - min_y)
    
    violation = 0.0
    for i in range(len(polys)):
        for j in range(i + 1, len(polys)):
            d = polys[i].distance(polys[j])
            if d < 0.1:
                violation += (0.1 - d)
    return side, violation

t0 = time.time()
side, viol = eval_candidate(baseline['placements'])
t1 = time.time()
print(f"Eval took {(t1-t0)*1000:.2f}ms: side={side:.2f}, viol={viol:.4f}")
