import json
from shapely.geometry import Polygon
from shapely.affinity import rotate, translate

with open('problem.json') as f: prob = json.load(f)
parts = {p['type']: Polygon(p['polygon']) for p in prob['parts']}

clip = parts['cable-clip']
fork = parts['fork-bracket']

# In current pairing:
# clip is at (0, 14, 0), fork is at (84.12, 0, 90).
# Bounds: [0, 0, 84.12, 76].
# Width is 84.12, height is 76.

# But what if clip is at (0, 0) and fork is at something else?
# What is the SMALLEST bounding box for 1 clip and 1 fork?
best = []
for r_c in [0, 90, 180, 270]:
    c_rot = rotate(clip, r_c, origin=(0, 0))
    minx, miny = c_rot.bounds[0], c_rot.bounds[1]
    c_norm = translate(c_rot, -minx, -miny)
    
    for r_f in [0, 90, 180, 270]:
        f_rot = rotate(fork, r_f, origin=(0, 0))
        f_minx, f_miny = f_rot.bounds[0], f_rot.bounds[1]
        f_norm = translate(f_rot, -f_minx, -f_miny)
        
        for dx in range(-85, 86):
            for dy in range(-85, 86):
                f_trans = translate(f_norm, dx, dy)
                d = c_norm.distance(f_trans)
                if 0.1 <= d <= 0.2:
                    min_x = min(c_norm.bounds[0], f_trans.bounds[0])
                    max_x = max(c_norm.bounds[2], f_trans.bounds[2])
                    min_y = min(c_norm.bounds[1], f_trans.bounds[1])
                    max_y = max(c_norm.bounds[3], f_trans.bounds[3])
                    w = max_x - min_x
                    h = max_y - min_y
                    best.append((w*h, w, h, max(w, h), r_c, r_f, dx, dy, d))

best.sort()
print("Top 10 smallest bounding boxes for (clip, fork):")
for b in best[:10]:
    print(f"area={b[0]:.1f}, w={b[1]:.1f}, h={b[2]:.1f}, max_dim={b[3]:.1f}, r_c={b[4]}, r_f={b[5]}, dx={b[6]}, dy={b[7]}, d={b[8]:.3f}")
