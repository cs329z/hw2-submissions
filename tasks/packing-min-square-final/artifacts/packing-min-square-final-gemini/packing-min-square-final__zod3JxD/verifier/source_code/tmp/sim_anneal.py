import sys; sys.path.insert(0, '/app')
import json, copy, math, random, time
from geometry import transform, verify
from variant_check import score

problem = json.load(open('/app/problem.json'))
baseline = json.load(open('/app/baseline.json'))
instances = {r['id']: r['type'] for r in problem['instances']}
parts = {p['type']: p['polygon'] for p in problem['parts']}

# Test evaluating side directly
def get_layout_metrics(rows):
    polygons = [transform(parts[instances[r['id']]], r) for r in rows]
    min_x = min(p.bounds[0] for p in polygons)
    max_x = max(p.bounds[2] for p in polygons)
    min_y = min(p.bounds[1] for p in polygons)
    max_y = max(p.bounds[3] for p in polygons)
    side = max(max_x - min_x, max_y - min_y)
    
    # check min gap
    min_gap = 1e9
    overlap = False
    for i in range(len(polygons)):
        for j in range(i + 1, len(polygons)):
            d = polygons[i].distance(polygons[j])
            if d < min_gap:
                min_gap = d
            if d < 0.1 - 1e-7:
                overlap = True
    return side, min_gap, overlap

print("Baseline metrics:", get_layout_metrics(baseline['placements']))
