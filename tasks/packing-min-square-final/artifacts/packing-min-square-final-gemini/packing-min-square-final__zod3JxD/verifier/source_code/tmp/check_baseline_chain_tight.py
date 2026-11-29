import sys; sys.path.insert(0, '/app')
import json, copy
from geometry import transform, verify
from variant_check import score

problem = json.load(open('/app/problem.json'))
baseline = json.load(open('/app/baseline.json'))

# What if gap was 0.101 instead of 0.150 between all consecutive parts?
# Gaps in bottom row:
# fork-bracket-1 stem into cable-clip-1: gap can decrease from 1.0 to 0.101 (delta = 0.899)
# fork-bracket-1 to stepped-link-4: gap was 0.150, can decrease to 0.101 (delta = 0.049)
# stepped-link-4 to stepped-link-1: gap was 0.150, can decrease to 0.101 (delta = 0.049)
# Total delta in bottom row = 0.899 + 0.049 + 0.049 = 0.997 mm!

# What about the middle row?
# cable-clip-3 and fork-bracket-3: gap was 1.0, can decrease by 0.899!
# stepped-link-3 to fork-bracket-3: gap was 1.15, can decrease!

# But notice: 0.997 mm reduction still leaves side at ~218.3 mm.
# Our sequence-pair arrangement already reached side = 218.202 mm!
