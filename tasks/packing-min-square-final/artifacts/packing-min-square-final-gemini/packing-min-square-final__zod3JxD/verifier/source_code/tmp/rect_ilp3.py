import sys, time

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

def solve(box_size):
    placed = [None] * 9
    
    def place(idx):
        if idx == 9:
            return True
        
        # Candidate positions:
        xs = {0.0}
        ys = {0.0}
        for k in range(idx):
            px, py, pw, ph = placed[k]
            xs.add(round(px + pw + GAP, 4))
            ys.add(round(py + ph + GAP, 4))
            xs.add(round(px, 4))
            ys.add(round(py, 4))
        
        for w, h in items[idx]:
            # Also right-align and top-align candidates for this w, h
            xs_curr = set(xs)
            ys_curr = set(ys)
            xs_curr.add(round(box_size - w, 4))
            ys_curr.add(round(box_size - h, 4))
            
            for k in range(idx):
                px, py, pw, ph = placed[k]
                xs_curr.add(round(px - w - GAP, 4))
                ys_curr.add(round(py - h - GAP, 4))
            
            candidates = sorted([(x, y) for x in xs_curr for y in ys_curr if 0 <= x <= box_size - w and 0 <= y <= box_size - h],
                                key=lambda pt: (round(pt[1], 2), round(pt[0], 2)))
            
            min_pos = (0.0, 0.0)
            if idx in [1, 2]:
                min_pos = (placed[idx-1][1], placed[idx-1][0])
            elif idx in [4, 5, 6, 7]:
                min_pos = (placed[idx-1][1], placed[idx-1][0])
                
            for x, y in candidates:
                if (y, x) < min_pos:
                    continue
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
        print(f"FOUND PACKING FOR BOX {box_size}!")
        for i, p in enumerate(placed):
            print(f"Item {i}: {p}")
        return placed
    else:
        print(f"No packing found for box {box_size}")
        return None

t0 = time.time()
sol = solve(214.5)
print("Search time:", time.time() - t0)
