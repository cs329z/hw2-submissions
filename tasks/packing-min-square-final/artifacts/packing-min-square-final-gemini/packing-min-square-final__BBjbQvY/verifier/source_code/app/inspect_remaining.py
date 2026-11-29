import json
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from geometry import transform

with open('problem.json') as f: prob = json.load(f)
with open('plan.json') as f: plan = json.load(f)
parts_dict = {p['type']: p['polygon'] for p in prob['parts']}
inst = {i['id']: i['type'] for i in prob['instances']}

rem_parts = [p for p in plan['placements'] if p['id'] not in ['stepped-link-1', 'stepped-link-2']]
polys = {p['id']: transform(parts_dict[inst[p['id']]], p) for p in rem_parts}

for pid, poly in polys.items():
    b = poly.bounds
    print(f"{pid:15}: X=[{b[0]:6.2f}, {b[2]:6.2f}] Y=[{b[1]:6.2f}, {b[3]:6.2f}]")
