import sys; sys.path.insert(0, '/app')
import json
from shapely.geometry import Polygon
from shapely.affinity import rotate, translate
from geometry import transform

p_step = Polygon([
    (0,4), (4,0), (51,0), (55,4), (55,18), (80,18), (84,22), (84,46),
    (80,50), (33,50), (29,46), (29,32), (4,32), (0,28)
])

# Try rotating one by 180 deg
p_rot180 = rotate(p_step, 180, origin=(0, 0))
# bounds of p_rot180: [-84, -50, 0, 0]
# translate so it's positive:
# if we translate by dx=84, dy=50:
for dx in range(80, 89):
    for dy in range(46, 55):
        p2 = translate(p_rot180, dx, dy)
        d = p_step.distance(p2)
        if d >= 0.1:
            # combined bounds
            minx = min(p_step.bounds[0], p2.bounds[0])
            maxx = max(p_step.bounds[2], p2.bounds[2])
            miny = min(p_step.bounds[1], p2.bounds[1])
            maxy = max(p_step.bounds[3], p2.bounds[3])
            w = maxx - minx
            h = maxy - miny
            if w <= 85 and h <= 51:
                print(f'dx={dx}, dy={dy}: dist={d:.3f}, combined bbox: {w:.1f} x {h:.1f}')
