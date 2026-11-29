import sys; sys.path.insert(0, '/app')
import json, copy, math, random, time
from geometry import transform
from shapely.affinity import translate, rotate
from shapely.geometry import Polygon
from variant_check import score

problem = json.load(open('/app/problem.json'))
baseline = json.load(open('/app/baseline.json'))
instances = {r['id']: r['type'] for r in problem['instances']}
parts = {p['type']: Polygon(p['polygon']) for p in problem['parts']}

# Let's write a continuous / discrete simulated annealing solver:
# State: for each part i: x, y, theta (theta in {0, 90, 180, 270})
# Precompute rotated polygons
rot_polys = {}
for p_type, poly in parts.items():
    rot_polys[p_type] = {}
    for rot in [0, 90, 180, 270]:
        rot_polys[p_type][rot] = transform(poly.exterior.coords, {'x': 0, 'y': 0, 'theta_deg': rot})

def evaluate(state):
    polys = []
    for r in state:
        bp = rot_polys[instances[r['id']]][int(r['theta_deg']) % 360]
        polys.append(translate(bp, r['x'], r['y']))
    
    min_x = min(p.bounds[0] for p in polys)
    max_x = max(p.bounds[2] for p in polys)
    min_y = min(p.bounds[1] for p in polys)
    max_y = max(p.bounds[3] for p in polys)
    side = max(max_x - min_x, max_y - min_y)
    
    # Overlap / violation
    violation = 0.0
    for i in range(len(polys)):
        pi = polys[i]
        for j in range(i + 1, len(polys)):
            pj = polys[j]
            d = pi.distance(pj)
            if d < 0.1:
                violation += (0.1 - d)
    return side, violation

