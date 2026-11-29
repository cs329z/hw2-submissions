import json, copy
from geometry import transform, verify
from variant_check import score

problem = json.load(open('/app/problem.json'))
baseline = json.load(open('/app/baseline.json'))
instances = {r['id']: r['type'] for r in problem['instances']}
parts = {p['type']: p['polygon'] for p in problem['parts']}

current = copy.deepcopy(baseline)

# Let's write an iterative coordinate compaction routine
def eval_layout(placements):
    return score(problem, {'placements': placements})

print("Initial score:", eval_layout(current['placements']))

# Directions to try moving parts: left, down, etc.
# But we can also use scipy.optimize or a greedy step descent.
