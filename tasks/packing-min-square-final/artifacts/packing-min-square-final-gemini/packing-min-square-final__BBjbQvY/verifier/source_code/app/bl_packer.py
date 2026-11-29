import json
import random
import time
import itertools
from shapely.geometry import Polygon, box
from shapely.affinity import rotate, translate
from geometry import transform, verify
from variant_check import score

with open('problem.json') as f: prob = json.load(f)
parts = {p['type']: Polygon(p['polygon']) for p in prob['parts']}

clip = parts['cable-clip']
fork = parts['fork-bracket']
link = parts['stepped-link']

# Pair unit:
# clip at (0, 14, 0), fork at (84.15, 0, 90)
# We can orient Pair in 4 directions: 0, 90, 180, 270
pair_subparts = [
    ('cable-clip', 0.0, 14.0, 0.0),
    ('fork-bracket', 84.15, 0.0, 90.0)
]

# Function to get subparts for an item:
# Items: P1, P2, P3, C4, L1, L2, L3, L4, L5
# For each item, allowed orientations and their subparts
def get_item_variants():
    variants = {}
    
    # Pair variants: 4 rotations
    p_vars = []
    for deg in [0, 90, 180, 270]:
        sub = []
        for ptype, x, y, th in pair_subparts:
            # rotate point (x, y) and orientation th around (0, 0)
            p = translate(rotate(parts[ptype], th, origin=(0, 0)), x, y)
            p_rot = rotate(p, deg, origin=(0, 0))
            # Wait, easier to get bounding box and normalized polygon
            sub.append(p_rot)
        # normalize to origin (0, 0)
        minx = min(p.bounds[0] for p in sub)
        miny = min(p.bounds[1] for p in sub)
        norm_sub = [translate(p, -minx, -miny) for p in sub]
        maxx = max(p.bounds[2] for p in norm_sub)
        maxy = max(p.bounds[3] for p in norm_sub)
        # Store metadata: list of (ptype, rel_x, rel_y, rel_th)
        # Let's verify:
        p_vars.append((maxx, maxy, norm_sub, deg))
    variants['P'] = p_vars
    
    # Clip variants:
    c_vars = []
    for deg in [0, 90, 180, 270]:
        p = rotate(clip, deg, origin=(0, 0))
        minx, miny = p.bounds[0], p.bounds[1]
        p_norm = translate(p, -minx, -miny)
        c_vars.append((p_norm.bounds[2], p_norm.bounds[3], [p_norm], deg))
    variants['C'] = c_vars
    
    # Link variants:
    l_vars = []
    for deg in [0, 90, 180, 270]:
        p = rotate(link, deg, origin=(0, 0))
        minx, miny = p.bounds[0], p.bounds[1]
        p_norm = translate(p, -minx, -miny)
        l_vars.append((p_norm.bounds[2], p_norm.bounds[3], [p_norm], deg))
    variants['L'] = l_vars
    
    return variants

v = get_item_variants()
print(f"P variants: {len(v['P'])}, C: {len(v['C'])}, L: {len(v['L'])}")
for i, var in enumerate(v['P']):
    print(f"  P rot {var[3]}: w={var[0]:.2f}, h={var[1]:.2f}")
