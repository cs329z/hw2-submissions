import sys; sys.path.append('/app')
import json
import numpy as np
from geometry import transform, verify
from variant_check import score

problem = json.load(open('/app/problem.json'))
baseline = json.load(open('/app/baseline.json'))

parts = {p['type']: p['polygon'] for p in problem['parts']}
instances = {inst['id']: inst['type'] for inst in problem['instances']}

def get_polys(placements):
    return [transform(parts[instances[p['id']]], p) for p in placements]

def check(placements):
    plan = {'placements': placements}
    res = score(problem, plan)
    return res

print(check(baseline['placements']))
