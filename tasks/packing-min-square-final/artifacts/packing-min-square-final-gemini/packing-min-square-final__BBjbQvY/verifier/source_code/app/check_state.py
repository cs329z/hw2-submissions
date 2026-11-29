import json
from variant_check import score

with open('problem.json') as f: prob = json.load(f)
with open('plan.json') as f: plan = json.load(f)

res = score(prob, plan)
print(json.dumps(res, indent=2))
