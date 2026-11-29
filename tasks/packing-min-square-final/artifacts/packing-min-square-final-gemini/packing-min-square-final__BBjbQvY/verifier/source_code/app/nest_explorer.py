import json
import shapely.affinity
from shapely.geometry import Polygon

with open('problem.json') as f: prob = json.load(f)
parts = {p['type']: Polygon(p['polygon']) for p in prob['parts']}

clip = parts['cable-clip']
fork = parts['fork-bracket']
link = parts['stepped-link']

# Can TWO clips nest together?
# Clip cavity is 50 deep, 26 high. Prongs are 14 high.
# If one clip is rotated 180 degrees, cavity faces cavity!
# Prong of one clip can enter cavity of other clip!
# Prong height is 14. Cavity height is 26. 14 < 26!
# Can two clips interlock face-to-face?
print("Testing clip-clip nesting...")
best_cc = []
for rot in [0, 90, 180, 270]:
    c_rot = shapely.affinity.rotate(clip, rot, origin=(0, 0))
    for dx in range(-70, 70):
        for dy in range(-60, 60):
            c2 = shapely.affinity.translate(c_rot, dx, dy)
            d = clip.distance(c2)
            if d >= 0.1:
                minx = min(clip.bounds[0], c2.bounds[0])
                maxx = max(clip.bounds[2], c2.bounds[2])
                miny = min(clip.bounds[1], c2.bounds[1])
                maxy = max(clip.bounds[3], c2.bounds[3])
                w, h = maxx - minx, maxy - miny
                best_cc.append((w*h, w, h, rot, dx, dy, d))

best_cc.sort()
print("Top 5 clip-clip pairs:")
for b in best_cc[:5]:
    print(b)
