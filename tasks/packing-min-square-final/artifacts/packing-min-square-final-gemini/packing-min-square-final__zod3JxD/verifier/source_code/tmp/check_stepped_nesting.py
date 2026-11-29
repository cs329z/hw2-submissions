import sys; sys.path.insert(0, '/app')
import json
from shapely.geometry import Polygon
from shapely.affinity import translate, rotate

problem = json.load(open('/app/problem.json'))
sl = Polygon([p for p in problem['parts'] if p['type'] == 'stepped-link'][0]['polygon'])
fb = Polygon([p for p in problem['parts'] if p['type'] == 'fork-bracket'][0]['polygon'])
cc = Polygon([p for p in problem['parts'] if p['type'] == 'cable-clip'][0]['polygon'])

shapes = [('sl', sl), ('fb', fb), ('cc', cc)]

for n1, s1 in shapes:
    for n2, s2 in shapes:
        best_box = 1e9
        best_cfg = None
        for r2 in [0, 90, 180, 270]:
            s2_rot = rotate(s2, r2, origin=(0, 0))
            for dx in range(-120, 120, 1):
                for dy in range(-120, 120, 1):
                    s2_trans = translate(s2_rot, dx, dy)
                    d = s1.distance(s2_trans)
                    if 0.1 <= d <= 0.8:
                        b1 = s1.bounds
                        b2 = s2_trans.bounds
                        w = max(b1[2], b2[2]) - min(b1[0], b2[0])
                        h = max(b1[3], b2[3]) - min(b1[1], b2[1])
                        area = w * h
                        if area < best_box:
                            best_box = area
                            best_cfg = (w, h, r2, dx, dy, d)
        if best_cfg:
            print(f'{n1} + {n2}: min bbox = {best_cfg[0]:.1f} x {best_cfg[1]:.1f} (area {best_box:.1f}), sum areas = {s1.area + s2.area:.1f}')
