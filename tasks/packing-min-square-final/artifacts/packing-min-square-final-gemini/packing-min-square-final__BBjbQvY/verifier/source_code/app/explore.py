import json
import itertools
from shapely.geometry import Polygon, box
from shapely.affinity import rotate, translate
from geometry import transform, verify
from variant_check import score

with open('problem.json') as f: prob = json.load(f)
with open('baseline.json') as f: base = json.load(f)
parts_dict = {p['type']: Polygon(p['polygon']) for p in prob['parts']}
inst = {i['id']: i['type'] for i in prob['instances']}

# Let's inspect all parts and their shapes
for name, poly in parts_dict.items():
    print(name, "bounds:", poly.bounds, "area:", poly.area)
