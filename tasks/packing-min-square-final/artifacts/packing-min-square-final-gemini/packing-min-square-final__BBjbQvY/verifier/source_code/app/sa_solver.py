import json
import math
import random
import time
import numpy as np
from shapely.geometry import Polygon, box
from shapely.affinity import rotate, translate
from shapely.strtree import STRtree
from geometry import transform, verify
from variant_check import score

with open('problem.json') as f: prob = json.load(f)
with open('baseline.json') as f: base = json.load(f)

# Load parts
parts_raw = {p['type']: Polygon(p['polygon']) for p in prob['parts']}
inst = {i['id']: i['type'] for i in prob['instances']}
pids = [i['id'] for i in prob['instances']]

# Precompute rotated parts
rot_polys = {}
for ptype, poly in parts_raw.items():
    rot_polys[ptype] = {deg: rotate(poly, deg, origin=(0, 0)) for deg in [0, 90, 180, 270]}

def get_poly(pid, x, y, deg):
    return translate(rot_polys[inst[pid]][deg], x, y)

print("Ready.")
