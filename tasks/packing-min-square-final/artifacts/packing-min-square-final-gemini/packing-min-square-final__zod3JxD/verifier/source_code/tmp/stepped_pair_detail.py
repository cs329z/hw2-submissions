import sys; sys.path.insert(0, '/app')
import json
from shapely.geometry import Polygon
from shapely.affinity import translate, rotate

problem = json.load(open('/app/problem.json'))
p = Polygon([p for p in problem['parts'] if p['type'] == 'stepped-link'][0]['polygon'])

# Rotate p by 180 degrees
p180 = rotate(p, 180, origin=(0, 0))
# Let's find dx, dy such that p and translate(p180, dx, dy) interlock and have gap >= 0.1!
best = []
for dx in range(60, 110):
    for dy in range(30, 70):
        cand = translate(p180, dx, dy)
        d = p.distance(cand)
        if 0.1 <= d <= 0.8:
            b1 = p.bounds
            b2 = cand.bounds
            minx = min(b1[0], b2[0])
            maxx = max(b1[2], b2[2])
            miny = min(b1[1], b2[1])
            maxy = max(b1[3], b2[3])
            w = maxx - minx
            h = maxy - miny
            best.append((w * h, w, h, dx, dy, d))

best.sort()
print("Top 10 pairs of 2 stepped-links (rotated 180):")
for b in best[:10]:
    print(f"Area={b[0]:.1f}, w={b[1]:.1f}, h={b[2]:.1f}, dx={b[3]}, dy={b[4]}, dist={b[5]:.4f}")
