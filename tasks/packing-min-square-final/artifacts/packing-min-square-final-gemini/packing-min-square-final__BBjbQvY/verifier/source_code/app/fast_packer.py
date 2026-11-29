import json
import math
import random
import time
import numpy as np
from shapely.geometry import Polygon, box
from shapely.affinity import rotate, translate
from shapely.strtree import STRtree

with open('problem.json') as f: prob = json.load(f)
with open('baseline.json') as f: base = json.load(f)

# Load base parts
raw_parts = {p['type']: Polygon(p['polygon']) for p in prob['parts']}
instances = prob['instances']

# Precompute 4 rotated variants for each part type
part_variants = {}
for ptype, poly in raw_parts.items():
    part_variants[ptype] = {}
    for deg in [0, 90, 180, 270]:
        p_rot = rotate(poly, deg, origin=(0, 0))
        part_variants[ptype][deg] = p_rot

def get_poly(ptype, x, y, deg):
    return translate(part_variants[ptype][deg], x, y)

print("Precomputed variants.")
