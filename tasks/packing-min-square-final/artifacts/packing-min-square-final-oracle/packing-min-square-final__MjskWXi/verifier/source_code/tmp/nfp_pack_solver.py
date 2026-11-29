import json
import time
import math
import random
import pickle
import numpy as np
from shapely.affinity import affine_transform
from shapely.geometry import box, Point, Polygon, MultiPolygon
from shapely.ops import unary_union
import sys
sys.path.append('/app')
from geometry import transform, verify
from variant_check import score

with open('/tmp/nfp_cache.pkl', 'rb') as f:
    nfp_cache = pickle.load(f)

problem = json.load(open('/app/problem.json'))
parts = {p['type']: p['polygon'] for p in problem['parts']}
instances = problem['instances']
inst_types = {i['id']: i['type'] for i in instances}
inst_ids = [i['id'] for i in instances]
rotations = [0.0, 90.0, 180.0, 270.0]

poly_rot = {}
for ptype, pts in parts.items():
    poly_rot[ptype] = {}
    for rot in rotations:
        poly_rot[ptype][rot] = transform(pts, {'x': 0.0, 'y': 0.0, 'theta_deg': rot})

def try_pack(order, max_side=214.5):
    # order is list of (pid, rot)
    placed = [] # list of (pid, ptype, rot, x, y, poly)
    placements = []
    
    # We want each part to stay within [0, max_side] x [0, max_side]
    # For a part (t, rot), its local bounds are:
    for pid, rot in order:
        ptype = inst_types[pid]
        p_base = poly_rot[ptype][rot]
        b = p_base.bounds # (minx, miny, maxx, maxy)
        w = b[2] - b[0]
        h = b[3] - b[1]
        
        # Candidate positions for translation (x, y):
        # The part must satisfy:
        # x + b[0] >= 0  => x >= -b[0]
        # x + b[2] <= max_side => x <= max_side - b[2]
        # y + b[1] >= 0  => y >= -b[1]
        # y + b[3] <= max_side => y <= max_side - b[3]
        min_tx = -b[0]
        max_tx = max_side - b[2]
        min_ty = -b[1]
        max_ty = max_side - b[3]
        
        if min_tx > max_tx or min_ty > max_ty:
            return None # Part doesn't even fit in max_side
            
        if not placed:
            # First part: place at bottom-left corner
            cand_x = min_tx
            cand_y = min_ty
            cand_p = affine_transform(p_base, [1, 0, 0, 1, cand_x, cand_y])
            placed.append((pid, ptype, rot, cand_x, cand_y, cand_p))
            placements.append({'id': pid, 'x': cand_x, 'y': cand_y, 'theta_deg': rot})
            continue
            
        # Collect forbidden region for (x, y) from placed parts:
        forbidden = []
        for pl_id, pl_type, pl_rot, pl_x, pl_y, pl_p in placed:
            # NFP between pl_part and new_part:
            # When pl_part is at (0, 0), new_part cannot be at any offset inside NFP(pl, new).
            # When pl_part is at (pl_x, pl_y), new_part cannot be at (x, y) inside pl_xy + NFP.
            nfp = nfp_cache[(pl_type, pl_rot, ptype, rot)]
            # Translate NFP by (pl_x, pl_y)
            trans_nfp = affine_transform(nfp, [1, 0, 0, 1, pl_x, pl_y])
            forbidden.append(trans_nfp)
            
        forbidden_union = unary_union(forbidden)
        
        # Valid region within container bounding box [min_tx, max_tx] x [min_ty, max_ty]:
        container_rect = box(min_tx, min_ty, max_tx, max_ty)
        valid_region = container_rect.difference(forbidden_union)
        
        if valid_region.is_empty:
            return None
            
        # We want to pick a point in valid_region that minimizes max(b[2]+x, b[3]+y) or bottom-left (y, then x)
        # Candidate points can be found on the boundary of valid_region:
        # Specifically, vertices of valid_region!
        candidate_points = []
        geoms = valid_region.geoms if hasattr(valid_region, 'geoms') else [valid_region]
        for g in geoms:
            if isinstance(g, Polygon):
                coords = list(g.exterior.coords)
                for pt in coords:
                    candidate_points.append(pt)
                for interior in g.interiors:
                    for pt in interior.coords:
                        candidate_points.append(pt)
                        
        if not candidate_points:
            return None
            
        # Pick candidate that minimizes:
        # 1) max(current_envelope_x, b[2] + x), max(current_envelope_y, b[3] + y)
        # 2) bottom-left: x + y
        best_pt = None
        best_score = 1e9
        
        # Envelope of already placed parts:
        env_x = max(pl_p.bounds[2] for _, _, _, _, _, pl_p in placed)
        env_y = max(pl_p.bounds[3] for _, _, _, _, _, pl_p in placed)
        
        for pt in candidate_points:
            cx, cy = pt[0], pt[1]
            # Ensure within container_rect bounds
            if cx < min_tx - 1e-7 or cx > max_tx + 1e-7 or cy < min_ty - 1e-7 or cy > max_ty + 1e-7:
                continue
            # Double-check Point(cx, cy) is not inside forbidden_union
            p_check = Point(cx, cy)
            if forbidden_union.contains(p_check):
                continue
                
            new_env_x = max(env_x, b[2] + cx)
            new_env_y = max(env_y, b[3] + cy)
            cand_side = max(new_env_x, new_env_y)
            score_val = cand_side * 1000.0 + (new_env_x + new_env_y) * 10.0 + (cx + cy)
            
            if score_val < best_score:
                best_score = score_val
                best_pt = (cx, cy)
                
        if best_pt is None:
            return None
            
        bx, by = best_pt
        cand_p = affine_transform(p_base, [1, 0, 0, 1, bx, by])
        placed.append((pid, ptype, rot, bx, by, cand_p))
        placements.append({'id': pid, 'x': bx, 'y': by, 'theta_deg': rot})
        
    return placements

print("Solver function defined.")
