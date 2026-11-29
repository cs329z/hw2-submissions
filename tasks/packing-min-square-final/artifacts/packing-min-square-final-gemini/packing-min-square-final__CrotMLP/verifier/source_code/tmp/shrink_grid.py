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

# Let's inspect baseline placements:
# Can we shrink the x positions of Row 1, Row 2, Row 3?
