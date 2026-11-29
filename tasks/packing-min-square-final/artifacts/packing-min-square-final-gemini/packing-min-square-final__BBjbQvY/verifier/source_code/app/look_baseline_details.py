import json
from geometry import transform
import shapely.affinity
from shapely.geometry import Polygon

with open('problem.json') as f: prob = json.load(f)
with open('baseline.json') as f: base = json.load(f)
parts_dict = {p['type']: p['polygon'] for p in prob['parts']}
inst = {i['id']: i['type'] for i in prob['instances']}

# In baseline, what are the pairwise clearances?
placements = {p['id']: p for p in base['placements']}
polys = {pid: transform(parts_dict[inst[pid]], p) for pid, p in placements.items()}

# Print all pairs with clearance < 1.0
close_pairs = []
for id1 in polys:
    for id2 in polys:
        if id1 < id2:
            d = polys[id1].distance(polys[id2])
            close_pairs.append((d, id1, id2))

close_pairs.sort()
print("Pairs with clearance < 2.0 mm:")
for d, id1, id2 in close_pairs:
    if d < 2.0:
        print(f"{id1:15} -- {id2:15} : {d:.4f} mm")
