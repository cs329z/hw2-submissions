import json
from geometry import transform

with open('problem.json') as f: prob = json.load(f)
with open('plan.json') as f: plan = json.load(f)
parts_dict = {p['type']: p['polygon'] for p in prob['parts']}
inst = {i['id']: i['type'] for i in prob['instances']}

polys = {p['id']: transform(parts_dict[inst[p['id']]], p) for p in plan['placements']}
pids = list(polys.keys())

for i in range(len(pids)):
    for j in range(i+1, len(pids)):
        d = polys[pids[i]].distance(polys[pids[j]])
        if d < 0.15:
            print(f"{pids[i]:15} -- {pids[j]:15}: {d:.6f}")
