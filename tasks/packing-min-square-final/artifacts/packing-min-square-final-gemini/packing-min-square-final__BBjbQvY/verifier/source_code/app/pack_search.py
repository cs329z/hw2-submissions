import json
import random
import time
from shapely.geometry import Polygon, box
from shapely.affinity import rotate, translate
from geometry import transform, verify
from variant_check import score

with open('problem.json') as f: prob = json.load(f)
parts = {p['type']: Polygon(p['polygon']) for p in prob['parts']}

# 9 items:
# 3 pairs: P1, P2, P3
# 1 clip: C4
# 5 links: L1..L5

# For each item, candidate bounding boxes:
# P: 84.2 x 76.1 or 76.1 x 84.2
# C: 68.1 x 54.1 or 54.1 x 68.1
# L: 84.1 x 50.1 or 50.1 x 84.1

# Can we pack 9 rectangles into 214.5 x 214.5 if we try random coordinate placements or bottom-left placement on grid?
# Let's test a simple grid placement!
W, H = 214.5, 214.5

items_def = [
    ('P1', [(84.2, 76.1), (76.1, 84.2)]),
    ('P2', [(84.2, 76.1), (76.1, 84.2)]),
    ('P3', [(84.2, 76.1), (76.1, 84.2)]),
    ('C4', [(68.1, 54.1), (54.1, 68.1)]),
    ('L1', [(84.1, 50.1), (50.1, 84.1)]),
    ('L2', [(84.1, 50.1), (50.1, 84.1)]),
    ('L3', [(84.1, 50.1), (50.1, 84.1)]),
    ('L4', [(84.1, 50.1), (50.1, 84.1)]),
    ('L5', [(84.1, 50.1), (50.1, 84.1)]),
]

# Can we find a packing of these 9 rectangles?
# Let's test bottom-left with corner points!
