import sys; sys.path.insert(0, '/app')
import json, copy
from geometry import transform
from variant_check import score

problem = json.load(open('/app/problem.json'))
baseline = json.load(open('/app/baseline.json'))
instances = {r['id']: r['type'] for r in problem['instances']}
parts = {p['type']: p['polygon'] for p in problem['parts']}

# Right side parts:
# stepped-link-1: x in [169.30, 219.30], y in [0, 84] (width 50, height 84)
# cable-clip-4:   x in [161.30, 215.30], y in [84.15, 152.15] (width 54, height 68)
# stepped-link-2: x in [135.30, 219.30], y in [152.30, 202.30] (width 84, height 50)

# Total height on the right:
# 0 to 84: stepped-link-1
# 84.15 to 152.15: cable-clip-4
# 152.30 to 202.30: stepped-link-2
# Total height = 202.30!
# Height on the right is only 202.30! (which is well below 214.5!)

# Now what is touching to the left of stepped-link-1?
# stepped-link-1: [169.30, 219.30] x [0, 84].
# To its left is stepped-link-4: [85.15, 169.15] x [0, 50].
# Gap between stepped-link-4 and stepped-link-1: 169.30 - 169.15 = 0.15mm!

# What is to the left of stepped-link-4?
# fork-bracket-1: [28.00, 85.00] x [0, 76].
# Gap between fork-bracket-1 and stepped-link-4: 85.15 - 85.00 = 0.15mm!

# What is to the left of fork-bracket-1?
# cable-clip-1: [0.00, 68.00] x [14, 68].
# Earlier we found:
# cable-clip-1 has dx in [-49.95, 0.90]!
# fork-bracket-1 has dx in [-0.90, 0.05]!
# That means fork-bracket-1 can move LEFT by 0.90 mm without hitting cable-clip-1!
print("fork-bracket-1 can move left by 0.90 mm!")
