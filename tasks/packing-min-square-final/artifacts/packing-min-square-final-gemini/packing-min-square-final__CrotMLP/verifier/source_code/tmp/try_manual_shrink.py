import sys; sys.path.append('/app')
import json
from shapely.geometry import Polygon
from shapely.affinity import rotate, translate
from geometry import transform
from variant_check import score

problem = json.load(open('/app/problem.json'))
baseline = json.load(open('/app/baseline.json'))

parts = {p['type']: Polygon(p['polygon']) for p in problem['parts']}
instances = {inst['id']: inst['type'] for inst in problem['instances']}

placements = {p['id']: dict(p) for p in baseline['placements']}

# Move sl5 down
placements['stepped-link-5']['y'] -= 5.0

# What if we shift sl1 left?
# sl1 was x=219.30, y=0.0, rot=90
# sl4 was x=85.15, y=0.0, rot=0
# cc3 was x=147.15, y=50.15, rot=90
# cc4 was x=215.30, y=84.15, rot=90
# sl2 was x=135.30, y=152.30, rot=0

plan = {'placements': list(placements.values())}
s = score(problem, plan)
print('Current score:', s)
