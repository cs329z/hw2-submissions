import json
from geometry import transform
from variant_check import score

with open('problem.json') as f: prob = json.load(f)
with open('baseline.json') as f: base = json.load(f)

# Let's clean up our coordinates so all gaps are >= 0.12 (well above 0.10)
# Start from baseline:
plan = json.loads(json.dumps(base))
p = {r['id']: r for r in plan['placements']}

# In baseline:
# stepped-link-5 was at (50.0, 135.3, 90.0)
# Shift stepped-link-5 down to 126.30:
p['stepped-link-5']['y'] = 126.30

# In middle row:
# fork-bracket-3, cable-clip-3, cable-clip-4 can move left by 0.9 mm
p['fork-bracket-3']['x'] -= 0.9
p['cable-clip-3']['x'] -= 0.9
p['cable-clip-4']['x'] -= 0.9

# In bottom row:
# fork-bracket-1 can move left from 85.0 to 84.20 (gap to cable-clip-1: 0.20)
p['fork-bracket-1']['x'] = 84.20
# stepped-link-4 can move left from 85.15 to 84.35 (gap to fork-bracket-1: 0.15)
p['stepped-link-4']['x'] = 84.35
# stepped-link-1 can move left from 219.30 to 218.50 (gap to stepped-link-4: 0.15)
p['stepped-link-1']['x'] = 218.50

# In top row:
# fork-bracket-2 can move left from 135.15 to 134.35 (gap to cable-clip-2: 0.20)
p['fork-bracket-2']['x'] = 134.35
# stepped-link-2 can move left from 135.30 to 134.50 (gap to fork-bracket-2: 0.15)
p['stepped-link-2']['x'] = 134.50

sc = score(prob, plan)
print("Cleaned up plan score:")
print(sc)

with open('plan.json', 'w') as f:
    json.dump(plan, f, indent=2)
