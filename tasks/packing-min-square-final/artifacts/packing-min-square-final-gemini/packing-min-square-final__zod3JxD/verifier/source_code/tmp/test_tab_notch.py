import sys; sys.path.insert(0, '/app')
import json
from shapely.geometry import Polygon
from shapely.affinity import translate, rotate
from geometry import transform

problem = json.load(open('/app/problem.json'))
parts = {p['type']: Polygon(p['polygon']) for p in problem['parts']}

sl = parts['stepped-link']
cc = parts['cable-clip']

# Let's search translations where sl tab goes into cc notch!
# cc: notch at [18, 68] x [14, 40]
# sl has tab: [0, 55] x [0, 18]? No, at [55, 84] x [18, 50] (width 29, height 32).
# Or at [0, 29] x [0, 32] (width 29, height 32).
# Or at [29, 55] x [0, 18] (height 18).
# Let's test all 4 rotations of sl and all 4 rotations of cc!
for r_sl in [0, 90, 180, 270]:
    sl_rot = rotate(sl, r_sl, origin=(0, 0))
    for r_cc in [0, 90, 180, 270]:
        cc_rot = rotate(cc, r_cc, origin=(0, 0))
        for dx in range(-90, 90, 1):
            for dy in range(-70, 70, 1):
                cand = translate(sl_rot, dx, dy)
                d = cc_rot.distance(cand)
                if 0.1 <= d <= 0.3:
                    # check union bounding box
                    b1 = cc_rot.bounds
                    b2 = cand.bounds
                    w = max(b1[2], b2[2]) - min(b1[0], b2[0])
                    h = max(b1[3], b2[3]) - min(b1[1], b2[1])
                    if w < 68 + 84 and h < 54 + 50:
                        # check area
                        if w * h < 6500:
                            print(f"Interlock: w={w:.1f}, h={h:.1f}, area={w*h:.1f}, r_cc={r_cc}, r_sl={r_sl}, dx={dx}, dy={dy}")
                            break
            else:
                continue
            break
