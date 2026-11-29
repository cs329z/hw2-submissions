import json

# Let's save our 218.45 solution as a working candidate
with open('/app/run_search.py') as f:
    # Run the setup and extract the placements
    pass

import copy
from run_search import state, eval_state
from geometry import verify
from variant_check import score

with open('problem.json') as f: prob = json.load(f)

placements = []
for pid, val in state.items():
    placements.append({'id': pid, 'x': round(val[0], 4), 'y': round(val[1], 4), 'theta_deg': float(val[2])})

plan = {'placements': placements}
sc = score(prob, plan)
print("Score of checkpoint:", sc)
if sc['valid'] and sc['reward'] > 0:
    with open('/app/plan.json', 'w') as f:
        json.dump(plan, f, indent=2)
    print("Updated plan.json with improved layout!")
