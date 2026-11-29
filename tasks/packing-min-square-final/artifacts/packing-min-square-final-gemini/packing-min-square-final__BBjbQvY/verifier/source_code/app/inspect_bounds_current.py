import json
from geometry import transform

with open('problem.json') as f: prob = json.load(f)
with open('plan.json') as f: plan = json.load(f)
parts_dict = {p['type']: p['polygon'] for p in prob['parts']}
inst = {i['id']: i['type'] for i in prob['instances']}

polys = {p['id']: transform(parts_dict[inst[p['id']]], p) for p in plan['placements']}

# Print part bounding boxes sorted by X
print("Sorted by X_max:")
for pid, poly in sorted(polys.items(), key=lambda it: it[1].bounds[2], reverse=True):
    b = poly.bounds
    print(f"{pid:15}: X=[{b[0]:6.2f}, {b[2]:6.2f}] Y=[{b[1]:6.2f}, {b[3]:6.2f}]")
