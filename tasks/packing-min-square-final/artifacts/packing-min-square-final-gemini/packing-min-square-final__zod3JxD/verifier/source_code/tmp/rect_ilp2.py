import sys, time

# Items:
# C0, C1, C2: 85x76
# S0, S1, S2, S3, S4: 84x50
# K0: 68x54

# Total 9 items.
# Let's search all valid floorplans of these 9 items with backtracking!
# To do it fast:
# Bounding box is BOX x BOX = 214.5 x 214.5.
# Let's discretize to 0.05 or 0.1 mm, or keep exact floats.
# Every placed item must be supported at x (either x=0 or x=x_j + w_j + GAP)
# and at y (either y=0 or y=y_k + h_k + GAP).
# For 9 items, this corner-placement search with pruning takes seconds if we prune properly!

GAP = 0.12
BOX = 214.5

items = [
    # 3 C's
    [(85.0, 76.0), (76.0, 85.0)],
    [(85.0, 76.0), (76.0, 85.0)],
    [(85.0, 76.0), (76.0, 85.0)],
    # 5 S's
    [(84.0, 50.0), (50.0, 84.0)],
    [(84.0, 50.0), (50.0, 84.0)],
    [(84.0, 50.0), (50.0, 84.0)],
    [(84.0, 50.0), (50.0, 84.0)],
    [(84.0, 50.0), (50.0, 84.0)],
    # 1 K
    [(68.0, 54.0), (54.0, 68.0)],
]

# Symmetry breaking:
# C0, C1, C2 are identical: require idx0 < idx1 < idx2 in order of (x, y)
# S0..S4 are identical: require idx0 < idx1 < ... in order of (x, y)

def solve():
    placed = [None] * 9
    
    # We can place items in order 0, 1, ..., 8
    # For item i:
    def place(idx):
        if idx == 9:
            return True
        
        # Candidate positions:
        # x candidates: 0, and for each placed p: p.x + p.w + GAP
        # y candidates: 0, and for each placed p: p.y + p.h + GAP
        xs = {0.0}
        ys = {0.0}
        for k in range(idx):
            px, py, pw, ph = placed[k]
            xs.add(round(px + pw + GAP, 4))
            ys.add(round(py + ph + GAP, 4))
        
        # Filter candidate points
        candidates = []
        for x in xs:
            for y in ys:
                if x <= BOX and y <= BOX:
                    candidates.append((x, y))
        
        # Sort candidates
        candidates.sort(key=lambda pt: (round(pt[1], 2), round(pt[0], 2)))
        
        # Symmetry constraint:
        # If idx in [1, 2], must have pos >= placed[idx-1]
        # If idx in [4, 5, 6, 7], must have pos >= placed[idx-1]
        min_pos = (0.0, 0.0)
        if idx in [1, 2]:
            prev_x, prev_y, _, _ = placed[idx - 1]
            min_pos = (prev_y, prev_x)
        elif idx in [4, 5, 6, 7]:
            prev_x, prev_y, _, _ = placed[idx - 1]
            min_pos = (prev_y, prev_x)
        
        for w, h in items[idx]:
            for x, y in candidates:
                if (y, x) < min_pos:
                    continue
                if x + w > BOX or y + h > BOX:
                    continue
                # check collision with already placed
                collision = False
                for k in range(idx):
                    px, py, pw, ph = placed[k]
                    if not (x + w + GAP <= px or px + pw + GAP <= x or y + h + GAP <= py or py + ph + GAP <= y):
                        collision = True
                        break
                if not collision:
                    placed[idx] = (x, y, w, h)
                    if place(idx + 1):
                        return True
                    placed[idx] = None
        return False

    if place(0):
        print("FOUND PACKING!")
        for i, p in enumerate(placed):
            print(f"Item {i}: {p}")
        return placed
    else:
        print("No packing found with standard corner points.")
        return None

t0 = time.time()
sol = solve()
print("Search time:", time.time() - t0)
