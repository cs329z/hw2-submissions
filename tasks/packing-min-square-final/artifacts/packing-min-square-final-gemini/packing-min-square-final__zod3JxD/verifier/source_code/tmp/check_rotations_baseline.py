import sys; sys.path.insert(0, '/app')
import json, copy
from geometry import transform
from variant_check import score

problem = json.load(open('/app/problem.json'))
baseline = json.load(open('/app/baseline.json'))
instances = {r['id']: r['type'] for r in problem['instances']}
parts = {p['type']: p['polygon'] for p in problem['parts']}

# Let's inspect the SVG visual layout in ASCII:
# Left column:
# (0, 14) cable-clip-1
# (0, 76.15) stepped-link-3
# (0, 135.3) stepped-link-5

# Wait! stepped-link-5 has width 50, height 84.
# stepped-link-3 has width 84, height 50.
# cable-clip-1 has width 68, height 54.
