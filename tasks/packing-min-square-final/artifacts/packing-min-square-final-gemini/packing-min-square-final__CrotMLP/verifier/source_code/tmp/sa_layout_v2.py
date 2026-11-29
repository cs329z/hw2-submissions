import sys; sys.path.append('/app')
import json
import math
import random
import time
from shapely.geometry import Polygon, box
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

# Try bottom-left packing with dense candidate points (step 1mm)
def try_pack(order, orientations):
    placed_polys = []
    placements = []
    
    # We maintain occupied envelope / grid
    for pid in order:
        deg = orientations[pid]
        p_raw = part_polys[pid][deg]
        minx, miny, maxx, maxy = p_raw.bounds
        p_norm = translate(p_raw, -minx, -miny)
        w = maxx - minx
        h = maxy - miny
        
        # Candidate positions:
        # We can look for bottom-left positions:
        cands = [(0.0, 0.0)]
        for p in placed_polys:
            bx0, by0, bx1, by1 = p.bounds
            cands.append((round(bx1 + 0.15, 2), round(by0, 2)))
            cands.append((round(bx0, 2), round(by1 + 0.15, 2)))
            cands.append((round(bx1 + 0.15, 2), 0.0))
            cands.append((0.0, round(by1 + 0.15, 2)))
            # Also vertex corners
            for vx, vy in p.exterior.coords:
                cands.append((round(vx + 0.15, 2), round(vy + 0.15, 2)))
                cands.append((round(vx + 0.15, 2), round(vy - h - 0.15, 2)))
                cands.append((round(vx - w - 0.15, 2), round(vy + 0.15, 2)))
                
        # Filter cands
        valid_cands = []
        for cx, cy in cands:
            if 0 <= cx and 0 <= cy and cx + w <= 214.5 and cy + h <= 214.5:
                valid_cands.append((cx, cy))
        valid_cands = sorted(list(set(valid_cands)), key=lambda pt: (max(pt[0]+w, pt[1]+h), pt[1], pt[0]))
        
        found = None
        for cx, cy in valid_cands:
            cand_poly = translate(p_norm, cx, cy)
            overlap = False
            for p in placed_polys:
                if cand_poly.distance(p) < 0.1:
                    overlap = True
                    break
            if not overlap:
                found = (cx, cy, cand_poly)
                break
                
        if not found:
            return None
            
        placed_polys.append(found[2])
        placements.append({
            'id': pid,
            'x': round(found[0] - minx, 4),
            'y': round(found[1] - miny, 4),
            'theta_deg': float(deg)
        })
        
    return placements

t0 = time.time()
print("Starting search...")
best_s = 999
for trial in range(500):
    if time.time() - t0 > 15:
        break
    order = list(instances)
    random.shuffle(order)
    orientations = {pid: random.choice([0, 90, 180, 270]) for pid in instances}
    res = try_pack(order, orientations)
    if res:
        plan = {'placements': res}
        s = score(problem, plan)
        if s['valid']:
            print(f"Trial {trial}: side={s['occupied_square_side_mm']:.2f}")
            if s['occupied_square_side_mm'] < best_s:
                best_s = s['occupied_square_side_mm']
            if s['occupied_square_side_mm'] <= 214.5:
                print("SUCCESS!")
                json.dump(plan, open('/tmp/candidate_plan.json', 'w'), indent=2)
                break
print(f"Done trials. Best side found: {best_s}")
