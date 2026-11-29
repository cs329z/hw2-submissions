import json
import copy
from geometry import transform, verify
from variant_check import score

with open('problem.json') as f: prob = json.load(f)
with open('baseline.json') as f: base = json.load(f)

# Let's see what happens if we simply move stepped-link-5 down!
plan = copy.deepcopy(base)
for p in plan['placements']:
    if p['id'] == 'stepped-link-5':
        p['y'] = 126.30

s = score(prob, plan)
print("After moving sl5 down:", s)
