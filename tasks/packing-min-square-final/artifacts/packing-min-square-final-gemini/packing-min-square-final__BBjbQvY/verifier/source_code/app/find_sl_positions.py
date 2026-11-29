import json
from shapely.geometry import Polygon, box
from shapely.affinity import rotate, translate
from shapely.ops import unary_union
from geometry import transform

with open('problem.json') as f: prob = json.load(f)
with open('plan.json') as f: plan = json.load(f)
parts_dict = {p['type']: Polygon(p['polygon']) for p in prob['parts']}
inst = {i['id']: i['type'] for i in prob['instances']}

# We remove stepped-link-1 and stepped-link-2
remaining = [transform(prob['parts'][0]['polygon'] if inst[p['id']]=='cable-clip' else prob['parts'][1]['polygon'] if inst[p['id']]=='fork-bracket' else prob['parts'][2]['polygon'], p) 
             for p in plan['placements'] if p['id'] not in ['stepped-link-1', 'stepped-link-2']]

u = unary_union(remaining)
target_box = box(0, 0, 214.5, 214.5)

# Stepped link
sl = parts_dict['stepped-link']

# Find all valid placements (x, y, rot) for stepped-link inside target_box with clearance >= 0.1 to u
candidates = []
for rot in [0, 90, 180, 270]:
    sl_rot = rotate(sl, rot, origin=(0, 0))
    minx, miny = sl_rot.bounds[0], sl_rot.bounds[1]
    sl_norm = translate(sl_rot, -minx, -miny)
    w, h = sl_norm.bounds[2], sl_norm.bounds[3]
    
    # scan x in [0, 214.5 - w], y in [0, 214.5 - h]
    # with step 1 mm
    for x in range(0, int(214.5 - w) + 1):
        for y in range(0, int(214.5 - h) + 1):
            p = translate(sl_norm, x, y)
            if u.distance(p) >= 0.10:
                candidates.append((rot, x, y, p))

print(f"Found {len(candidates)} valid candidate placements for 1 stepped link!")

# Now find if there are TWO candidates that don't overlap with each other!
pair_found = []
for i in range(len(candidates)):
    p1 = candidates[i][3]
    for j in range(i + 1, len(candidates)):
        p2 = candidates[j][3]
        if p1.distance(p2) >= 0.10:
            pair_found.append((candidates[i], candidates[j]))
            print("FOUND A VALID PAIR OF PLACEMENTS FOR BOTH STEPPED-LINKS!")
            print("Link 1:", candidates[i][:3])
            print("Link 2:", candidates[j][:3])
            break
    if pair_found:
        break

if not pair_found:
    print("No non-overlapping pair found among discrete 1mm grid positions.")
