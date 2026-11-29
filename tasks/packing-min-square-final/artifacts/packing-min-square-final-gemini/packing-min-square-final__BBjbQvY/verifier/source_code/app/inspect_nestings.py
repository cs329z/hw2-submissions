import json
from shapely.geometry import Polygon
from shapely.affinity import rotate, translate

with open('problem.json') as f: prob = json.load(f)
parts = {p['type']: Polygon(p['polygon']) for p in prob['parts']}

clip = parts['cable-clip']
fork = parts['fork-bracket']
link = parts['stepped-link']

# Let's inspect the shapes of clip and fork:
print("Clip coords:", list(clip.exterior.coords))
print("Fork coords:", list(fork.exterior.coords))
print("Link coords:", list(link.exterior.coords))
