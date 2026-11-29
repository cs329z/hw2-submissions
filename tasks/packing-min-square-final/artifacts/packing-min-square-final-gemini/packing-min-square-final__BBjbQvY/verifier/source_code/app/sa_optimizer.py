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

parts_raw = {p['type']: Polygon(p['polygon']) for p in prob['parts']}
inst = {i['id']: i['type'] for i in prob['instances']}

# Precompute rotated polygons for 0, 90, 180, 270
polys_rot = {}
for ptype, poly in parts_raw.items():
    polys_rot[ptype] = {ang: rotate(poly, ang, origin=(0, 0)) for ang in [0, 90, 180, 270]}

def make_poly(pid, x, y, theta):
    ptype = inst[pid]
    return translate(polys_rot[ptype][theta], x, y)

print("Precomputed rot polygons.")

def evaluate_layout(placements, target_side=214.5, min_gap=0.1):
    # Returns (is_valid, side, min_gap, total_penalty)
    # placements is dict: pid -> (x, y, theta)
    polys = [make_poly(pid, p[0], p[1], p[2]) for pid, p in placements.items()]
    pids = list(placements.keys())
    
    # Bounding box
    min_x = min(p.bounds[0] for p in polys)
    max_x = max(p.bounds[2] for p in polys)
    min_y = min(p.bounds[1] for p in polys)
    max_y = max(p.bounds[3] for p in polys)
    span_x = max_x - min_x
    span_y = max_y - min_y
    side = max(span_x, span_y)
    
    # Clearance check
    overlap_penalty = 0.0
    min_d = 1e9
    n = len(polys)
    for i in range(n):
        pi = polys[i]
        bi = pi.bounds
        for j in range(i + 1, n):
            pj = polys[j]
            bj = pj.bounds
            # Quick bounding box distance check
            # if bounding boxes are separated by more than min_d, skip
            dx = max(0.0, bi[0] - bj[2], bj[0] - bi[2])
            dy = max(0.0, bi[1] - bj[3], bj[1] - bi[3])
            if dx >= min_gap and dy >= min_gap:
                continue
            d = pi.distance(pj)
            if d < min_d:
                min_d = d
            if d < min_gap:
                overlap_penalty += (min_gap - d) ** 2
                
    # Tray penalty
    tray_penalty = max(0.0, side - target_side) ** 2
    
    return side, min_d, overlap_penalty, tray_penalty

print("Evaluation function ready.")
