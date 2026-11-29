import json
from geometry import transform
import shapely.affinity
from shapely.geometry import Polygon

with open('problem.json') as f: prob = json.load(f)
with open('baseline.json') as f: base = json.load(f)
parts_dict = {p['type']: p['polygon'] for p in prob['parts']}
inst = {i['id']: i['type'] for i in prob['instances']}

# Baseline parts
placements = {p['id']: p for p in base['placements']}
polys = {pid: transform(parts_dict[inst[pid]], p) for pid, p in placements.items()}

# Let's inspect pairwise clearances in baseline:
for id1 in polys:
    for id2 in polys:
        if id1 < id2:
            d = polys[id1].distance(polys[id2])
            if d < 5.0:
                print(f"{id1:15} -- {id2:15}: {d:.2f} mm")
