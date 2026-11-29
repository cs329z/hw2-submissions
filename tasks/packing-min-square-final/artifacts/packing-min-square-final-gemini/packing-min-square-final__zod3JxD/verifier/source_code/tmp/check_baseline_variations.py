import sys; sys.path.insert(0, '/app')
import json, copy
from geometry import transform, verify
from variant_check import score

problem = json.load(open('/app/problem.json'))
baseline = json.load(open('/app/baseline.json'))
instances = {r['id']: r['type'] for r in problem['instances']}
parts = {p['type']: p['polygon'] for p in problem['parts']}

# Can we move parts individually to find slack?
# Let's test moving each part in 4 directions (-x, +x, -y, +y) and see how far it can move while remaining valid!
rows = copy.deepcopy(baseline['placements'])

for r in rows:
    part_id = r['id']
    orig_x = r['x']
    orig_y = r['y']
    
    # test dx negative
    max_neg_dx = 0
    for step in range(1, 1000):
        dx = -step * 0.05
        r['x'] = orig_x + dx
        res = score(problem, {'placements': rows})
        if res['valid']:
            max_neg_dx = dx
        else:
            break
    r['x'] = orig_x
    
    # test dx positive
    max_pos_dx = 0
    for step in range(1, 1000):
        dx = step * 0.05
        r['x'] = orig_x + dx
        res = score(problem, {'placements': rows})
        if res['valid']:
            max_pos_dx = dx
        else:
            break
    r['x'] = orig_x
    
    # test dy negative
    max_neg_dy = 0
    for step in range(1, 1000):
        dy = -step * 0.05
        r['y'] = orig_y + dy
        res = score(problem, {'placements': rows})
        if res['valid']:
            max_neg_dy = dy
        else:
            break
    r['y'] = orig_y

    # test dy positive
    max_pos_dy = 0
    for step in range(1, 1000):
        dy = step * 0.05
        r['y'] = orig_y + dy
        res = score(problem, {'placements': rows})
        if res['valid']:
            max_pos_dy = dy
        else:
            break
    r['y'] = orig_y

    print(f"{part_id:15s}: dx in [{max_neg_dx:6.2f}, {max_pos_dx:6.2f}], dy in [{max_neg_dy:6.2f}, {max_pos_dy:6.2f}]")
