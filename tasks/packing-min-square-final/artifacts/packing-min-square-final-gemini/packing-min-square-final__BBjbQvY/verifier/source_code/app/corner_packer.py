import itertools
import random
import time

items_def = [
    ('P1', [(84.2, 76.1), (76.1, 84.2)]),
    ('P2', [(84.2, 76.1), (76.1, 84.2)]),
    ('P3', [(84.2, 76.1), (76.1, 84.2)]),
    ('C4', [(68.1, 54.1), (54.1, 68.1)]),
    ('L1', [(84.1, 50.1), (50.1, 84.1)]),
    ('L2', [(84.1, 50.1), (50.1, 84.1)]),
    ('L3', [(84.1, 50.1), (50.1, 84.1)]),
    ('L4', [(84.1, 50.1), (50.1, 84.1)]),
    ('L5', [(84.1, 50.1), (50.1, 84.1)]),
]

W, H = 214.5, 214.5

def pack(item_order, orient_choice):
    # Corner point algorithm
    placed = [] # list of (x, y, w, h)
    corners = [(0.0, 0.0)]
    
    for idx in item_order:
        name, orients = items_def[idx]
        w, h = orients[orient_choice[idx]]
        
        # Sort corners by x + y or y, x
        best_pt = None
        for cx, cy in sorted(corners, key=lambda p: (p[1], p[0])):
            if cx + w <= W + 1e-6 and cy + h <= H + 1e-6:
                # Check overlap with placed
                overlap = False
                for px, py, pw, ph in placed:
                    if not (cx + w <= px or cx >= px + pw or cy + h <= py or cy >= py + ph):
                        overlap = True
                        break
                if not overlap:
                    best_pt = (cx, cy)
                    break
        if best_pt is None:
            return None
            
        bx, by = best_pt
        placed.append((bx, by, w, h))
        # Add new corners
        corners.append((bx + w, by))
        corners.append((bx, by + h))
        
    return placed

# Run random searches
t0 = time.time()
found = None
trials = 0
while time.time() - t0 < 5:
    trials += 1
    order = list(range(9))
    random.shuffle(order)
    orients = [random.randint(0, 1) for _ in range(9)]
    res = pack(order, orients)
    if res is not None:
        found = (order, orients, res)
        break

print(f"Trials: {trials}, Found: {found is not None}")
