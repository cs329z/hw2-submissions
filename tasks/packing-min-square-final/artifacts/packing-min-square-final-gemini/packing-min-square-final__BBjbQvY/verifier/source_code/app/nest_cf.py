import json
import shapely.affinity
from shapely.geometry import Polygon

with open('problem.json') as f: prob = json.load(f)
parts = {p['type']: Polygon(p['polygon']) for p in prob['parts']}

clip = parts['cable-clip']
fork = parts['fork-bracket']
link = parts['stepped-link']

# What pairs (clip, fork), (fork, link), (link, link), (clip, link) nest well?
for nameA, pA in [('clip', clip), ('fork', fork), ('link', link)]:
    for nameB, pB in [('clip', clip), ('fork', fork), ('link', link)]:
        if nameA > nameB: continue
        best = []
        for rot in [0, 90, 180, 270]:
            pB_rot = shapely.affinity.rotate(pB, rot, origin=(0, 0))
            for dx in range(-85, 86, 2):
                for dy in range(-85, 86, 2):
                    p2 = shapely.affinity.translate(pB_rot, dx, dy)
                    d = pA.distance(p2)
                    if d >= 0.1:
                        minx = min(pA.bounds[0], p2.bounds[0])
                        maxx = max(pA.bounds[2], p2.bounds[2])
                        miny = min(pA.bounds[1], p2.bounds[1])
                        maxy = max(pA.bounds[3], p2.bounds[3])
                        w, h = maxx - minx, maxy - miny
                        best.append((w*h, w, h, max(w, h), rot, dx, dy, d))
        best.sort()
        b = best[0]
        print(f"{nameA} + {nameB}: best box area={b[0]:.1f}, w={b[1]:.1f}, h={b[2]:.1f}, max_dim={b[3]:.1f}")
