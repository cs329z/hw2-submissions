import sys, time
from itertools import permutations

# Let's test with BOX=219.3 first to see if it finds baseline-like solutions!
GAP = 0.12
BOX = 219.3

rect_types = [
    ('C', [(85.0, 76.0), (76.0, 85.0)]),
    ('C', [(85.0, 76.0), (76.0, 85.0)]),
    ('C', [(85.0, 76.0), (76.0, 85.0)]),
    ('S', [(84.0, 50.0), (50.0, 84.0)]),
    ('S', [(84.0, 50.0), (50.0, 84.0)]),
    ('S', [(84.0, 50.0), (50.0, 84.0)]),
    ('S', [(84.0, 50.0), (50.0, 84.0)]),
    ('S', [(84.0, 50.0), (50.0, 84.0)]),
    ('K', [(68.0, 54.0), (54.0, 68.0)]),
]

def overlaps(r1, r2):
    x1, y1, w1, h1 = r1
    x2, y2, w2, h2 = r2
    if x1 + w1 + GAP <= x2 or x2 + w2 + GAP <= x1: return False
    if y1 + h1 + GAP <= y2 or y2 + h2 + GAP <= y1: return False
    return True

def solve(placed, remaining_indices, box_size):
    if not remaining_indices:
        return placed
    
    idx = remaining_indices[0]
    rem = remaining_indices[1:]
    
    xs = {0.0}
    ys = {0.0}
    for p in placed:
        xs.add(round(p[0] + p[2] + GAP, 4))
        ys.add(round(p[1] + p[3] + GAP, 4))
        xs.add(round(p[0], 4))
        ys.add(round(p[1], 4))
    
    candidate_points = sorted([(x, y) for x in xs for y in ys], key=lambda pt: (max(pt[0], pt[1]), pt[1], pt[0]))
    
    for w, h in rect_types[idx][1]:
        for x, y in candidate_points:
            if x + w > box_size or y + h > box_size:
                continue
            cand = (x, y, w, h, rect_types[idx][0], idx)
            clash = False
            for p in placed:
                if overlaps(cand[:4], p[:4]):
                    clash = True
                    break
            if not clash:
                placed.append(cand)
                res = solve(placed, rem, box_size)
                if res:
                    return res
                placed.pop()
    return None

res = solve([], [0, 3, 4, 8, 1, 5, 6, 2, 7], 219.3)
print("Order 1 at 219.3:", res is not None)
