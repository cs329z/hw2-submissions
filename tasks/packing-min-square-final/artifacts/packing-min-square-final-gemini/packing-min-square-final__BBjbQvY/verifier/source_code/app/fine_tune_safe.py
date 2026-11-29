import json
import copy
from geometry import transform, verify
from variant_check import score

with open('problem.json') as f: prob = json.load(f)
with open('plan.json') as f: plan = json.load(f)

# Ensure min gap >= 0.101
parts_dict = {p['type']: p['polygon'] for p in prob['parts']}
inst = {i['id']: i['type'] for i in prob['instances']}

sc = score(prob, plan)
print("Current score:", sc)
