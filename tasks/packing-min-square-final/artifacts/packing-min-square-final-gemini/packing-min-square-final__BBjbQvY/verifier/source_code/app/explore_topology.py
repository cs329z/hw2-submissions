import json
import itertools
from shapely.geometry import Polygon
from shapely.affinity import rotate, translate
from geometry import transform, verify

with open('problem.json') as f: prob = json.load(f)
with open('baseline.json') as f: base = json.load(f)

# Let's inspect the baseline SVG visually or examine the parts in detail
# The 12 parts are:
# 4 cable-clips (68x54)
# 3 fork-brackets (76x57)
# 5 stepped-links (84x50)

# Total area: 30714 mm^2
# 214.5^2 = 46010 mm^2

# Let's print out all 12 part polygons vertices and their symmetries:
print("Instances:")
for inst in prob['instances']:
    print(inst['id'], inst['type'])
