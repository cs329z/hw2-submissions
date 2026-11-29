import sys; sys.path.insert(0, '/app')
import json
from shapely.geometry import Polygon
from geometry import transform

problem = json.load(open('/app/problem.json'))
parts = {p['type']: Polygon(p['polygon']) for p in problem['parts']}

# Let's test pairs of shapes at 0, 90, 180, 270 degrees
types = list(parts.keys())
print("Types:", types)
# cable-clip, fork-bracket, stepped-link
