import json
from geometry import transform

with open('problem.json') as f: prob = json.load(f)
with open('baseline.json') as f: base = json.load(f)

parts_dict = {p['type']: p['polygon'] for p in prob['parts']}
inst = {i['id']: i['type'] for i in prob['instances']}
polys = {p['id']: transform(parts_dict[inst[p['id']]], p) for p in base['placements']}

# Sort parts by y_min, then x_min
sorted_parts = sorted(polys.items(), key=lambda item: (item[1].bounds[1], item[1].bounds[0]))
for pid, poly in sorted_parts:
    b = poly.bounds
    print(f"{pid:15}: X=[{b[0]:6.2f}, {b[2]:6.2f}] Y=[{b[1]:6.2f}, {b[3]:6.2f}]")
