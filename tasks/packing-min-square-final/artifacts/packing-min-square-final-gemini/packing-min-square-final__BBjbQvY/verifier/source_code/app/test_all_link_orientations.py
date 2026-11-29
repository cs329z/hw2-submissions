import json
import itertools
from geometry import transform, verify
from variant_check import score

with open('problem.json') as prob_f: prob = json.load(prob_f)
with open('baseline.json') as base_f: base = json.load(base_f)

# Let's see: in baseline, what if the parts are translated/rotated?
# Can we formulate a nonlinear/integer optimization or use scipy.optimize.minimize?
