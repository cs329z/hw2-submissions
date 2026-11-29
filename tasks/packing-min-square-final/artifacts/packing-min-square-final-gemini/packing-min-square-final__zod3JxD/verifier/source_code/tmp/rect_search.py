import sys, time

# Items:
# 3 of C: (85, 76)
# 5 of S: (84, 50)
# 1 of K: (68, 54)

# We want bounding box W <= 214.5 and H <= 214.5, with gap 0.1 between all parts.
# Let item sizes be exact:
# C: (85.0, 76.0)
# S: (84.0, 50.0)
# K: (68.0, 54.0)
GAP = 0.12
BOX = 214.5

# An arrangement of non-overlapping rectangles:
# Each placed rectangle i has (x, y, w, h).
# For valid placement: x + w <= BOX, y + h <= BOX.
# For any two rects i, j:
# (xi + wi + GAP <= xj) or (xj + wj + GAP <= xi) or (yi + hi + GAP <= yj) or (yj + hj + GAP <= yi)

# Candidate positions for placing a new rectangle:
# (0, 0), and all corners (xi + wi + GAP, yj), (xi, yj + hj + GAP), etc.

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
    # r = (x, y, w, h)
    x1, y1, w1, h1 = r1
    x2, y2, w2, h2 = r2
    if x1 + w1 + GAP <= x2 or x2 + w2 + GAP <= x1: return False
    if y1 + h1 + GAP <= y2 or y2 + h2 + GAP <= y1: return False
    return True

solutions = []

def solve(placed, remaining_indices):
    if not remaining_indices:
        solutions.append(list(placed))
        print("FOUND SOLUTION!", placed)
        return True
    
    idx = remaining_indices[0]
    rem = remaining_indices[1:]
    
    # Candidate positions:
    xs = {0.0}
    ys = {0.0}
    for p in placed:
        xs.add(p[0] + p[2] + GAP)
        ys.add(p[1] + p[3] + GAP)
        xs.add(p[0])
        ys.add(p[1])
    
    candidate_points = sorted([(x, y) for x in xs for y in ys], key=lambda pt: (max(pt[0], pt[1]), pt[1], pt[0]))
    
    for w, h in rect_types[idx][1]:
        for x, y in candidate_points:
            if x + w > BOX or y + h > BOX:
                continue
            cand = (x, y, w, h, rect_types[idx][0], idx)
            # check overlap
            clash = False
            for p in placed:
                if overlaps(cand[:4], p[:4]):
                    clash = True
                    break
            if not clash:
                placed.append(cand)
                if solve(placed, rem):
                    return True
                placed.pop()
    return False

t0 = time.time()
print("Starting search...")
solve([], list(range(len(rect_types))))
print("Done in", time.time() - t0, "solutions found:", len(solutions))
