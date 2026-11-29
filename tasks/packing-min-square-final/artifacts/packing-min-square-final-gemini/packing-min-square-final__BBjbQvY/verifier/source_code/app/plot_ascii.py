import json
from geometry import transform
from shapely.geometry import Point

def print_plan(plan_file):
    with open('problem.json') as f: prob = json.load(f)
    with open(plan_file) as f: plan = json.load(f)

    parts_dict = {p['type']: p['polygon'] for p in prob['parts']}
    inst = {i['id']: i['type'] for i in prob['instances']}
    polys = {p['id']: transform(parts_dict[inst[p['id']]], p) for p in plan['placements']}

    min_x = min(p.bounds[0] for p in polys.values())
    max_x = max(p.bounds[2] for p in polys.values())
    min_y = min(p.bounds[1] for p in polys.values())
    max_y = max(p.bounds[3] for p in polys.values())
    print(f"Bounds: X=[{min_x:.2f}, {max_x:.2f}] (span={max_x-min_x:.2f}), Y=[{min_y:.2f}, {max_y:.2f}] (span={max_y-min_y:.2f}), side={max(max_x-min_x, max_y-min_y):.2f}")

print_plan('baseline.json')
