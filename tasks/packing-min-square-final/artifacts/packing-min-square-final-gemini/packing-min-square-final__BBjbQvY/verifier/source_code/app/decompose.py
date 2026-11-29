import json
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union

with open('problem.json') as f: prob = json.load(f)
parts = {p['type']: Polygon(p['polygon']) for p in prob['parts']}

# Let's see: Can we decompose each polygon into a set of axis-aligned rectangles?
# All 3 parts are rectilinear with 45-degree chamfers!
# If we replace chamfers with outer rectangles (or inner rectangles):
# How many vertices do they have?
# cable-clip: 12 vertices
# fork-bracket: 10 vertices
# stepped-link: 14 vertices
for name, poly in parts.items():
    print(name, len(poly.exterior.coords))
