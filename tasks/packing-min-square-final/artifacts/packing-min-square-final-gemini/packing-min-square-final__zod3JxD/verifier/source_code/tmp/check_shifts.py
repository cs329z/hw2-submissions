import sys; sys.path.insert(0, '/app')
import json, copy
from geometry import transform, verify
from variant_check import score

problem = json.load(open('/app/problem.json'))
baseline = json.load(open('/app/baseline.json'))

# Let's test what happens if we shift stepped-link-5 and cable-clip-2:
# What blocked cable-clip-2 when moving down was fork-bracket-2.
# But what if we move fork-bracket-2 as well?
# What blocks fork-bracket-2 from moving down?
# In baseline: fork-bracket-2 y=[135.30, 211.30].
# Below fork-bracket-2 is fork-bracket-3 at y=[78.15, 135.15].
# Between fork-bracket-3 (y=135.15) and fork-bracket-2 (y=135.30) is 0.15mm gap!
# So fork-bracket-2 cannot move down without moving fork-bracket-3!
# Can fork-bracket-3 move down?
# Below fork-bracket-3 is cable-clip-3 (y=[50.15, 118.15]).
# Distance between cable-clip-3 and fork-bracket-3 is 1.0mm!
# fork-bracket-3 stem/opening faces cable-clip-3.
# Can fork-bracket-3 move down?
