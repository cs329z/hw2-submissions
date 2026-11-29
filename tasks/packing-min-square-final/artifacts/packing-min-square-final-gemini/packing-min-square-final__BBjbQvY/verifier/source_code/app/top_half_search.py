import json
import itertools
from shapely.geometry import Polygon, box
from shapely.affinity import rotate, translate
from geometry import transform, verify
from variant_check import score

with open('problem.json') as f: prob = json.load(f)
parts = {p['type']: Polygon(p['polygon']) for p in prob['parts']}

# Let's test placing the remaining parts in a 214.5 x 130 area!
