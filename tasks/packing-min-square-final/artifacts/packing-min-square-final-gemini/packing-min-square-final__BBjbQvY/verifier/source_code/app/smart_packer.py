import json
import itertools
from shapely.geometry import Polygon, box
from shapely.affinity import rotate, translate

with open('problem.json') as f: prob = json.load(f)
parts = {p['type']: Polygon(p['polygon']) for p in prob['parts']}

clip = parts['cable-clip']
fork = parts['fork-bracket']
link = parts['stepped-link']

# Let's create the canonical Pair (clip + fork):
# Pair H: width 84.1, height 76.0
# clip at (0, 14, 0)
# fork at (84.1, 0, 90)
# Pair V: width 76.0, height 84.1 (rotate Pair H by 90)
