import sys; sys.path.insert(0, '/app')
import json
from geometry import transform
from shapely.ops import nearest_points

problem = json.load(open('/app/problem.json'))
baseline = json.load(open('/app/baseline.json'))
instances = {r['id']: r['type'] for r in problem['instances']}
parts = {p['type']: p['polygon'] for p in problem['parts']}
rows = baseline['placements']
polygons = {r['id']: transform(parts[instances[r['id']]], r) for r in rows}

for i, r1 in enumerate(rows):
    p1 = polygons[r1['id']]
    for j, r2 in enumerate(rows[i+1:], i+1):
        p2 = polygons[r2['id']]
        d = p1.distance(p2)
        if d < 0.2:
            pt1, pt2 = nearest_points(p1, p2)
            id1 = r1['id']
            id2 = r2['id']
            print(f"{id1:15s} - {id2:15s}: dist={d:.4f}, pt1=({pt1.x:.2f},{pt1.y:.2f}), pt2=({pt2.x:.2f},{pt2.y:.2f})")
