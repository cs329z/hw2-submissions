import sys; sys.path.insert(0, '/app')
import json
from geometry import transform

problem = json.load(open('/app/problem.json'))
baseline = json.load(open('/app/baseline.json'))
instances = {r['id']: r['type'] for r in problem['instances']}
parts = {p['type']: p['polygon'] for p in problem['parts']}
rows = baseline['placements']
polygons = {r['id']: transform(parts[instances[r['id']]], r) for r in rows}

# Print exact bounding box of each part:
for r in rows:
    b = polygons[r['id']].bounds
    print(f"{r['id']:15s}: x=[{b[0]:6.2f}, {b[2]:6.2f}], y=[{b[1]:6.2f}, {b[3]:6.2f}], rot={r['theta_deg']}")
