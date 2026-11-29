import json
import random
import time
from shapely.geometry import Polygon, box
from shapely.affinity import rotate, translate
from geometry import transform, verify
from variant_check import score

with open('problem.json') as f: prob = json.load(f)

# Canonical shapes:
# P: Pair (clip + fork)
# C: Clip
# L: Link

# Let's define the parts in a Pair:
# In Pair H:
# clip: x=0, y=14, rot=0
# fork: x=84.1, y=0, rot=90
# bounds: [0, 0, 84.1, 76]

# Let's test a raster placement algorithm on a grid of 0.5 mm or 1 mm!
# The box is 214.5 x 214.5.
# We place 9 objects one by one using bottom-left heuristic with various orderings!
