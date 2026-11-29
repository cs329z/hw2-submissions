import sys; sys.path.insert(0, '/app')
import json
from geometry import transform
from shapely.ops import nearest_points

problem = json.load(open('/app/problem.json'))
baseline = json.load(open('/app/baseline.json'))
instances = {r['id']: r['type'] for r in problem['instances']}
parts = {p['type']: p['polygon'] for p in problem['parts']}
polygons = {r['id']: transform(parts[instances[r['id']]], r) for r in baseline['placements']}

p_sl2 = polygons['stepped-link-2']
p_fb2 = polygons['fork-bracket-2']
p_cc4 = polygons['cable-clip-4']

pt1, pt2 = nearest_points(p_sl2, p_fb2)
print("sl2 - fb2 nearest points:", pt1, pt2)
pt3, pt4 = nearest_points(p_sl2, p_cc4)
print("sl2 - cc4 nearest points:", pt3, pt4)
