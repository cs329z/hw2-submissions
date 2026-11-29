import sys; sys.path.insert(0, '/app')
import json, copy
from geometry import transform
from variant_check import score

problem = json.load(open('/app/problem.json'))
baseline = json.load(open('/app/baseline.json'))

# In baseline, can we reduce the baseline side by shifting parts?
# We already found: stepped-link-5 can move down by 4.8 mm, bringing y_max from 219.3 to 214.5!
# What is left to bring side to <= 214.5?
# ONLY x_max needs to decrease from 219.3 to 214.5!
# That is a reduction of 4.8 mm in x!

# Which parts are at x > 214.5 in baseline?
# stepped-link-1: x in [169.30, 219.30]
# cable-clip-4: x in [161.30, 215.30]
# stepped-link-2: x in [135.30, 219.30]

# All three parts need to move left by at least:
# stepped-link-1: 219.30 - 214.5 = 4.8 mm
# cable-clip-4: 215.30 - 214.5 = 0.8 mm
# stepped-link-2: 219.30 - 214.5 = 4.8 mm

# If stepped-link-1, cable-clip-4, stepped-link-2 move left by 4.8 mm, what do they hit?
