import sys; sys.path.insert(0, '/app')
import json
from shapely.geometry import Polygon

problem = json.load(open('/app/problem.json'))
p = Polygon([p for p in problem['parts'] if p['type'] == 'stepped-link'][0]['polygon'])
coords = list(p.exterior.coords)
print("Stepped link outline:")
for i, pt in enumerate(coords[:-1]):
    print(f"  {i:2d}: ({pt[0]:4.1f}, {pt[1]:4.1f}) -> ({coords[i+1][0]:4.1f}, {coords[i+1][1]:4.1f})")
