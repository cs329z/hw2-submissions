import sys; sys.path.insert(0, '/app')
import json
from variant_check import score

problem = json.load(open('/app/problem.json'))
new_plan = json.load(open('/tmp/test_plan.json')) if False else None

