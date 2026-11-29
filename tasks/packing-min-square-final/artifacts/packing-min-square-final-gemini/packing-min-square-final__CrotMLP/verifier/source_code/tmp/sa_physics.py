import sys; sys.path.append('/app')
import json
import math
import random
import time
import numpy as np
from shapely.geometry import Polygon, Point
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

# Start from baseline, but sl5 y shifted down
state = {p['id']: [float(p['x']), float(p['y']), float(p['theta_deg'])] for p in baseline['placements']}
state['stepped-link-5'][1] -= 5.0

# Try gradient descent / force-directed relaxation
# Target box: L x L where L starts at 219.0 and decreases to 214.0
L = 218.5
t0 = time.time()

def get_polys(s):
    return [translate(part_polys[pid][int(s[pid][2]) % 360], s[pid][0], s[pid][1]) for pid in instances]

polys = get_polys(state)
# Find center of mass
# Repulsive forces between parts that are closer than 0.15mm
# Inward forces from walls [0, L] x [0, L]

best_plan = None
best_side = 219.3

for step in range(5000):
    if time.time() - t0 > 15:
        break
        
    forces = {pid: [0.0, 0.0] for pid in instances}
    
    # Pairwise forces
    for i in range(12):
        pid1 = instances[i]
        p1 = polys[i]
        c1 = p1.centroid
        for j in range(i+1, 12):
            pid2 = instances[j]
            p2 = polys[j]
            c2 = p2.centroid
            d = p1.distance(p2)
            if d < 0.2:
                # repulsion
                # vector from c2 to c1
                vx = c1.x - c2.x
                vy = c1.y - c2.y
                dist = math.hypot(vx, vy) + 1e-4
                vx /= dist
                vy /= dist
                mag = (0.2 - d) * 10.0
                forces[pid1][0] += vx * mag
                forces[pid1][1] += vy * mag
                forces[pid2][0] -= vx * mag
                forces[pid2][1] -= vy * mag
                
    # Wall inward forces towards [0, L]
    for i in range(12):
        pid = instances[i]
        p = polys[i]
        b = p.bounds
        if b[0] < 0: forces[pid][0] += (0 - b[0]) * 5.0
        if b[1] < 0: forces[pid][1] += (0 - b[1]) * 5.0
        if b[2] > L: forces[pid][0] -= (b[2] - L) * 5.0
        if b[3] > L: forces[pid][1] -= (b[3] - L) * 5.0
        
    # Apply forces with damping
    max_f = max(math.hypot(f[0], f[1]) for f in forces.values())
    lr = min(0.1, 0.5 / (max_f + 1e-4))
    
    for pid in instances:
        state[pid][0] += forces[pid][0] * lr
        state[pid][1] += forces[pid][1] * lr
        
    polys = get_polys(state)
    
    # Check if valid
    min_d = min(polys[i].distance(polys[j]) for i in range(12) for j in range(i+1, 12))
    if min_d >= 0.1:
        min_x = min(p.bounds[0] for p in polys)
        max_x = max(p.bounds[2] for p in polys)
        min_y = min(p.bounds[1] for p in polys)
        max_y = max(p.bounds[3] for p in polys)
        cur_side = max(max_x - min_x, max_y - min_y)
        if cur_side < best_side:
            best_side = cur_side
            print(f"Step {step}: new valid side = {best_side:.4f}, min_d = {min_d:.4f}")
            if L > cur_side - 0.5:
                L = cur_side - 0.5

print(f"Best side: {best_side:.4f}")
