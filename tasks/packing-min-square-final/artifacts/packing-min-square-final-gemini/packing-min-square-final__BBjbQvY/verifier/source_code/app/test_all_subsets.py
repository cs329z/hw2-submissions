import json

# Let's inspect the baseline coordinates again:
with open('baseline.json') as f: base = json.load(f)
p = {r['id']: r for r in base['placements']}

# In baseline:
# cable-clip-1: (0, 14, 0)
# fork-bracket-1: (85, 0, 90)
# stepped-link-4: (85.15, 0, 0)
# stepped-link-1: (219.3, 0, 90)
# cable-clip-3: (147.15, 50.15, 90)
# fork-bracket-3: (161.15, 135.15, 180)
# cable-clip-4: (215.3, 84.15, 90)
# stepped-link-5: (50.0, 135.3, 90)
# cable-clip-2: (50.15, 149.3, 0)
# fork-bracket-2: (135.15, 135.3, 90)
# stepped-link-2: (135.3, 152.3, 0)
# stepped-link-3: (0, 76.15, 0)

# Notice:
# What if stepped-link-1 was placed at the top?
# Above stepped-link-2:
# stepped-link-2 was at y in [152.3, 202.3].
# What if stepped-link-1 is placed at the top, or stepped-link-4 is placed vertically?
