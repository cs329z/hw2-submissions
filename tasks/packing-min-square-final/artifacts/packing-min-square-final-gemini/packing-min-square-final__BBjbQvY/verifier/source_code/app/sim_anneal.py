import json
import math
import random
import time
import numpy as np
from shapely.geometry import Polygon, box
from shapely.affinity import affine_transform
from variant_check import score

with open('problem.json') as f:
    prob = json.load(f)
with open('baseline.json') as f:
    base = json.load(f)

parts = {p['type']: p['polygon'] for p in prob['parts']}
inst = {i['id']: i['type'] for i in prob['instances']}

def get_poly(pid, x, y, theta):
    angle = math.radians(theta)
    c, s = math.cos(angle), math.sin(angle)
    return affine_transform(Polygon(parts[inst[pid]]), [c, -s, s, c, x, y])

print("Setup completed.")
