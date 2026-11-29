import itertools

# We have 9 items:
# P1, P2, P3: each can be 85 (height 76) or 76 (height 85)
# C4: 68 (height 54) or 54 (height 68)
# L1, L2, L3, L4, L5: each can be 84 (height 50) or 50 (height 84)

items = ['P1', 'P2', 'P3', 'C4', 'L1', 'L2', 'L3', 'L4', 'L5']
item_options = {
    'P1': [(85, 76), (76, 85)],
    'P2': [(85, 76), (76, 85)],
    'P3': [(85, 76), (76, 85)],
    'C4': [(68, 54), (54, 68)],
    'L1': [(84, 50), (50, 84)],
    'L2': [(84, 50), (50, 84)],
    'L3': [(84, 50), (50, 84)],
    'L4': [(84, 50), (50, 84)],
    'L5': [(84, 50), (50, 84)],
}

# We want to partition the 9 items into 3 rows (or 4 rows? wait, could there be rows of 2 or 4 items?)
# Let's test all partitions of 9 items into rows where:
# 1) for each row, sum of widths + (k-1)*0.1 <= 214.5
# 2) sum of max heights of rows + 2*0.1 <= 214.5

# Let's test: can 9 items be in 3 rows (sizes 3, 3, 3) or (2, 3, 4) or (3, 4, 2)?
print("Testing row partitions...")

# A row is a tuple of items, each with chosen orientation (w, h)
# Let's find all possible rows from subsets of items that fit in width <= 214.5
from collections import Counter

types = ['P', 'P', 'P', 'C', 'L', 'L', 'L', 'L', 'L']
type_options = {
    'P': [(85, 76), (76, 85)],
    'C': [(68, 54), (54, 68)],
    'L': [(84, 50), (50, 84)]
}

# For any multiset of types and their orientations:
# What row combinations of width <= 214.5 exist?
all_possible_rows = []
for k in [2, 3, 4]:
    for combo in itertools.combinations_with_replacement(['P', 'C', 'L'], k):
        # check if count does not exceed available
        c = Counter(combo)
        if c['P'] <= 3 and c['C'] <= 1 and c['L'] <= 5:
            # try orientations
            for orients in itertools.product(*[type_options[t] for t in combo]):
                total_w = sum(o[0] for o in orients) + (k - 1) * 0.15
                if total_w <= 214.5:
                    max_h = max(o[1] for o in orients)
                    all_possible_rows.append((c, max_h, total_w, list(zip(combo, orients))))

print(f"Total valid candidate rows: {len(all_possible_rows)}")

# Now find 3 rows that cover exactly 3 'P', 1 'C', 5 'L' and sum of max_h <= 214.5
target_counts = Counter(types)
solutions = []
for i, r1 in enumerate(all_possible_rows):
    for j, r2 in enumerate(all_possible_rows[i:]):
        for r3 in all_possible_rows[i+j:]:
            if r1[0] + r2[0] + r3[0] == target_counts:
                total_h = r1[1] + r2[1] + r3[1] + 2 * 0.15
                if total_h <= 214.5:
                    solutions.append((total_h, r1, r2, r3))

print(f"Found {len(solutions)} 3-row shelf solutions with total height <= 214.5!")
for sol in solutions[:10]:
    total_h, r1, r2, r3 = sol
    print(f"Total H = {total_h:.2f}:")
    for r in [r1, r2, r3]:
        print(f"  w={r[2]:.2f}, h={r[1]}: {[f'{t}({w}x{h})' for t, (w, h) in r[3]]}")
