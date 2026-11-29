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

# Try bottom-left packing heuristic with random orderings and orientations
def pack_sequence(order, orientations):
    # order: list of pids
    # orientations: dict pid -> deg
    placed_polys = []
    placements = []
    
    # Grid of candidate positions
    for pid in order:
        deg = orientations[pid]
        poly0 = part_polys[pid][deg]
        minx, miny, maxx, maxy = poly0.bounds
        poly = translate(poly0, -minx, -miny)
        w = maxx - minx
        h = maxy - miny
        
        # Candidate x, y coords: 0, or along edges of placed parts
        x_cands = [0.0]
        y_cands = [0.0]
        for p in placed_polys:
            b = p.bounds
            x_cands.extend([b[2] + 0.15, max(0.0, b[0] - w - 0.15)])
            y_cands.extend([b[3] + 0.15, max(0.0, b[1] - h - 0.15)])
            
        x_cands = sorted(list(set([round(x, 2) for x in x_cands if 0 <= x <= 214.5 - w])))
        y_cands = sorted(list(set([round(y, 2) for y in y_cands if 0 <= y <= 214.5 - h])))
        
        best_pos = None
        best_score = 1e9
        
        for y in y_cands:
            for x in x_cands:
                test_poly = translate(poly, x, y)
                if test_poly.bounds[2] > 214.5 or test_poly.bounds[3] > 214.5:
                    continue
                # check overlap with placed
                overlap = False
                for p in placed_polys:
                    if test_poly.distance(p) < 0.1:
                        overlap = True
                        break
                if not overlap:
                    # evaluate score: max(width, height) + 0.1 * (x + y)
                    cur_w = max(test_poly.bounds[2], max([p.bounds[2] for p in placed_polys] + [0]))
                    cur_h = max(test_poly.bounds[3], max([p.bounds[3] for p in placed_polys] + [0]))
                    s = max(cur_w, cur_h) * 1000 + (cur_w + cur_h) * 10 + (x + y)
                    if s < best_score:
                        best_score = s
                        best_pos = (x, y, test_poly)
                        # greedy early exit if very low
                        break
            if best_pos and best_score < 1000 * 214.5:
                # can continue searching or break
                pass
                
        if best_pos is None:
            return None
            
        placed_polys.append(best_pos[2])
        # get transform translation
        # test_poly was translated by (x - minx, y - miny)
        placements.append({
            'id': pid,
            'x': round(best_pos[0] - minx, 4),
            'y': round(best_pos[1] - miny, 4),
            'theta_deg': float(deg)
        })
        
    return placements

print("Testing random greedy packings...")
for trial in range(100):
    order = list(instances)
    random.shuffle(order)
    orientations = {pid: random.choice([0, 90, 180, 270]) for pid in instances}
    res = pack_sequence(order, orientations)
    if res:
        plan = {'placements': res}
        s = score(problem, plan)
        print(f"Trial {trial}: {s}")
        if s['valid'] and s['occupied_square_side_mm'] <= 214.5:
            print("FOUND FULL CREDIT SOLUTION!")
            break
