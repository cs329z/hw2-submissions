import json
import math
import time
import pickle
import numpy as np
from shapely.geometry import Polygon, MultiPolygon, Point
from shapely.affinity import affine_transform
from shapely.ops import unary_union, triangulate
from scipy.spatial import ConvexHull
import sys
sys.path.append('/app')
from geometry import transform

parts = json.load(open('/app/problem.json'))['parts']
parts_dict = {p['type']: p['polygon'] for p in parts}
types = ['cable-clip', 'fork-bracket', 'stepped-link']
rotations = [0.0, 90.0, 180.0, 270.0]

poly_rot = {}
for ptype in types:
    poly_rot[ptype] = {}
    for rot in rotations:
        p = transform(parts_dict[ptype], {'x': 0.0, 'y': 0.0, 'theta_deg': rot})
        poly_rot[ptype][rot] = p

def minkowski_sum(poly_A, poly_B):
    tri_A = triangulate(poly_A)
    tri_A = [t for t in tri_A if poly_A.contains(t.centroid)]
    tri_B = triangulate(poly_B)
    tri_B = [t for t in tri_B if poly_B.contains(t.centroid)]
    
    hull_polys = []
    for ta in tri_A:
        va = np.array(ta.exterior.coords)[:-1]
        for tb in tri_B:
            vb = np.array(tb.exterior.coords)[:-1]
            sums = (va[:, None, :] + vb[None, :, :]).reshape(-1, 2)
            hull = ConvexHull(sums)
            hull_polys.append(Polygon(sums[hull.vertices]))
            
    return unary_union(hull_polys)

# Precompute NFP for all pairs (t1, r1) and (t2, r2):
# Clearance = 0.1
# So NFP is minkowski_sum(p1.buffer(0.05), (-p2).buffer(0.05))
# or minkowski_sum(p1, -p2).buffer(0.10005)
nfp_cache = {}
t0 = time.time()
count = 0
for t1 in types:
    for r1 in rotations:
        p1 = poly_rot[t1][r1]
        for t2 in types:
            for r2 in rotations:
                p2 = poly_rot[t2][r2]
                p2_neg = affine_transform(p2, [-1, 0, 0, -1, 0, 0])
                # compute raw minkowski sum
                raw_ms = minkowski_sum(p1, p2_neg)
                # buffer by 0.1001 for safety clearance
                nfp = raw_ms.buffer(0.1001, resolution=4)
                nfp_cache[(t1, r1, t2, r2)] = nfp
                count += 1

t1 = time.time()
print(f"Computed all {count} NFPs in {t1-t0:.2f}s!")
with open('/tmp/nfp_cache.pkl', 'wb') as f:
    pickle.dump(nfp_cache, f)
print("Saved to /tmp/nfp_cache.pkl")
