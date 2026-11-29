import sys; sys.path.append('/app')
import json
import numpy as np
from geometry import transform
from variant_check import score

problem = json.load(open('/app/problem.json'))
baseline = json.load(open('/app/baseline.json'))

parts = {p['type']: p['polygon'] for p in problem['parts']}
instances = {inst['id']: inst['type'] for inst in problem['instances']}

placements = {p['id']: dict(p) for p in baseline['placements']}
# Baseline:
# We know sl5 can move down by 5mm:
placements['stepped-link-5']['y'] -= 5.0

# Let's inspect all parts and their current values
names = list(placements.keys())
coords = []
for name in names:
    coords.extend([placements[name]['x'], placements[name]['y']])

def eval_coords(c):
    temp = []
    for i, name in enumerate(names):
        temp.append({'id': name, 'x': c[2*i], 'y': c[2*i+1], 'theta_deg': placements[name]['theta_deg']})
    polys = [transform(parts[instances[r['id']]], r) for r in temp]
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
    return side, viol, temp

print("Base side, viol:", eval_coords(coords)[:2])
