import sys; sys.path.insert(0, '/app')
import json
from shapely.geometry import Polygon
from shapely.affinity import translate, rotate

problem = json.load(open('/app/problem.json'))
parts = {p['type']: Polygon(p['polygon']) for p in problem['parts']}

# Stepped link:
# [(0, 4), (4, 0), (51, 0), (55, 4), (55, 18), (80, 18), (84, 22), (84, 46),
#  (80, 50), (33, 50), (29, 46), (29, 32), (4, 32), (0, 28)]
# Let's inspect the stepped link shape carefully!
p = parts['stepped-link']
print("Stepped-link vertices:", list(p.exterior.coords))
