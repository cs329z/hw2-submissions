import json
import shapely.affinity
from shapely.geometry import Polygon

with open('problem.json') as f: prob = json.load(f)
sl = Polygon(prob['parts'][2]['polygon'])
print("sl area:", sl.area)
print("sl bounds:", sl.bounds) # (0, 0, 84, 50)

# Two stepped links:
# If one is at (0, 0, rot 0)
# Can another be at (dx, dy, rot) such that distance >= 0.1 and bounding box is small?
best = []
for rot in [0, 90, 180, 270]:
    sl_rot = shapely.affinity.rotate(sl, rot, origin=(0, 0))
    # scan dx in [-85, 85], dy in [-85, 85]
    for dx in range(-85, 85):
        for dy in range(-85, 85):
            sl2 = shapely.affinity.translate(sl_rot, dx, dy)
            d = sl.distance(sl2)
            if 0.1 <= d <= 0.2:
                # compute bounding box
                minx = min(sl.bounds[0], sl2.bounds[0])
                maxx = max(sl.bounds[2], sl2.bounds[2])
                miny = min(sl.bounds[1], sl2.bounds[1])
                maxy = max(sl.bounds[3], sl2.bounds[3])
                w = maxx - minx
                h = maxy - miny
                best.append((w*h, w, h, max(w, h), rot, dx, dy))

best.sort()
print("Top 10 pairs of 2 stepped links:")
for b in best[:10]:
    print(f"area={b[0]:.1f}, w={b[1]:.1f}, h={b[2]:.1f}, max_dim={b[3]:.1f}, rot={b[4]}, dx={b[5]}, dy={b[6]}")
