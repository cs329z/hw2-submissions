import itertools
import random
import time

# Items to pack:
# Rectangles: (w, h) with gap added!
# Minimum gap between distinct items is 0.1 mm.
# If we add 0.1 mm to each dimension:
# P: 84.2 x 76.1
# C: 68.1 x 54.1
# L: 84.1 x 50.1

items = [
    ('P1', 84.2, 76.1),
    ('P2', 84.2, 76.1),
    ('P3', 84.2, 76.1),
    ('C4', 68.1, 54.1),
    ('L1', 84.1, 50.1),
    ('L2', 84.1, 50.1),
    ('L3', 84.1, 50.1),
    ('L4', 84.1, 50.1),
    ('L5', 84.1, 50.1),
]

W = 214.5
H = 214.5

# Let's test standard 2D bin packing heuristics:
# Best Fit Decreasing, Guillotine / Maximal Rectangles
# Let's write a Maximal Rectangles 2D bin pack algorithm!

class MaxRectsBpp:
    def __init__(self, width, height):
        self.bin_w = width
        self.bin_h = height
        self.free_rects = [(0.0, 0.0, width, height)] # (x, y, w, h)
        
    def find_position(self, w, h, method='BSSF'):
        best_rect = None
        best_rot = False
        best_score = float('inf')
        
        for rot in [False, True]:
            rw, rh = (h, w) if rot else (w, h)
            if rw > self.bin_w or rh > self.bin_h:
                continue
            for fx, fy, fw, fh in self.free_rects:
                if fw >= rw and fh >= rh:
                    # Score by Shortest Side Fit
                    score = min(fw - rw, fh - rh)
                    if score < best_score:
                        best_score = score
                        best_rect = (fx, fy, rw, rh)
                        best_rot = rot
        return best_rect, best_rot
        
    def place(self, px, py, pw, ph):
        # Place rectangle and split overlapping free rects
        new_free = []
        for fx, fy, fw, fh in self.free_rects:
            # Check overlap
            if not (px >= fx + fw or px + pw <= fx or py >= fy + fh or py + ph <= fy):
                # Overlaps! Split free rect into up to 4 rects
                if px > fx and px < fx + fw:
                    new_free.append((fx, fy, px - fx, fh))
                if px + pw > fx and px + pw < fx + fw:
                    new_free.append((px + pw, fy, fx + fw - (px + pw), fh))
                if py > fy and py < fy + fh:
                    new_free.append((fx, fy, fw, py - fy))
                if py + ph > fy and py + ph < fy + fh:
                    new_free.append((fx, py + ph, fw, fy + fh - (py + ph)))
            else:
                new_free.append((fx, fy, fw, fh))
                
        # Filter redundant rectangles (contained within another free rect)
        filtered = []
        for i, r1 in enumerate(new_free):
            contained = False
            for j, r2 in enumerate(new_free):
                if i != j:
                    if (r2[0] <= r1[0] and r2[1] <= r1[1] and 
                        r2[0] + r2[2] >= r1[0] + r1[2] and 
                        r2[1] + r2[3] >= r1[1] + r1[3]):
                        contained = True
                        break
            if not contained:
                filtered.append(r1)
        self.free_rects = filtered

print("MaxRects defined.")

# Test permutations of items
success = None
for method in ['BSSF', 'BAF', 'BLSF']:
    for p in itertools.permutations(items):
        packer = MaxRectsBpp(W, H)
        placed = []
        possible = True
        for name, w, h in p:
            rect, rot = packer.find_position(w, h, method)
            if rect is None:
                possible = False
                break
            packer.place(rect[0], rect[1], rect[2], rect[3])
            placed.append((name, rect[0], rect[1], rect[2], rect[3]))
        if possible:
            print(f"SUCCESS with {method}!")
            success = placed
            break
    if success:
        break

if success:
    for s in success:
        print(s)
else:
    print("No simple bounding box packing found.")
