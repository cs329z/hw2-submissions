import json
from shapely.geometry import Polygon
from shapely.affinity import rotate, translate

with open('problem.json') as f: prob = json.load(f)
parts = {p['type']: Polygon(p['polygon']) for p in prob['parts']}

clip = parts['cable-clip']
fork = parts['fork-bracket']
link = parts['stepped-link']

# Check fork inside clip:
# In baseline: clip at 0 deg, fork at 90 deg.
# clip: [0, 68] x [0, 54]
# fork at 90 deg has bounds [-57, 0, 0, 76]
# If fork is translated to (85, 0):
f_trans = translate(rotate(fork, 90, origin=(0, 0)), 85, 0)
c_trans = translate(clip, 0, 14)
print("baseline pair gap:", c_trans.distance(f_trans))
print("baseline pair bounds:", [min(c_trans.bounds[0], f_trans.bounds[0]), min(c_trans.bounds[1], f_trans.bounds[1]), max(c_trans.bounds[2], f_trans.bounds[2]), max(c_trans.bounds[3], f_trans.bounds[3])])
