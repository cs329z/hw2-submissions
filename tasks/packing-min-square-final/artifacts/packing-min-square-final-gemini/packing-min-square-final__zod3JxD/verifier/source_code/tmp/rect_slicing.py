import sys, time

GAP = 0.12
MAX_DIM = 214.5

# Item types:
# 3 of C: [(85.0, 76.0), (76.0, 85.0)]
# 5 of S: [(84.0, 50.0), (50.0, 84.0)]
# 1 of K: [(68.0, 54.0), (54.0, 68.0)]

items = [
    ('C', 0), ('C', 1), ('C', 2),
    ('S', 0), ('S', 1), ('S', 2), ('S', 3), ('S', 4),
    ('K', 0)
]

def item_dims(typ):
    if typ == 'C': return [(85.0, 76.0), (76.0, 85.0)]
    if typ == 'S': return [(84.0, 50.0), (50.0, 84.0)]
    if typ == 'K': return [(68.0, 54.0), (54.0, 68.0)]

# Dynamic programming on subsets!
# There are 2^9 = 512 subsets!
# For each subset, what are the Pareto-optimal (width, height) bounding boxes?
# A box (w1, h1) dominates (w2, h2) if w1 <= w2 and h1 <= h2.
# 512 subsets is tiny!
memo = {}

def pareto_filter(boxes):
    # boxes is list of (w, h, tree)
    # sort by w asc, h desc
    boxes.sort(key=lambda b: (b[0], -b[1]))
    filtered = []
    min_h = 1e9
    for b in boxes:
        if b[0] > MAX_DIM or b[1] > MAX_DIM:
            continue
        if b[1] < min_h:
            filtered.append(b)
            min_h = b[1]
    return filtered

for mask in range(1, 1 << 9):
    # If single element
    bits = [i for i in range(9) if (mask & (1 << i))]
    if len(bits) == 1:
        i = bits[0]
        typ = items[i][0]
        boxes = []
        for w, h in item_dims(typ):
            boxes.append((w, h, (i, w, h)))
        memo[mask] = pareto_filter(boxes)
        continue
    
    # Try all partitions of mask into two non-empty disjoint submasks:
    # To avoid double counting, fix the lowest bit of mask to be in submask 1
    lowest_bit = mask & (-mask)
    sub = (mask - 1) & mask
    cand_boxes = []
    while sub > 0:
        if sub & lowest_bit:
            sub1 = sub
            sub2 = mask ^ sub1
            boxes1 = memo.get(sub1, [])
            boxes2 = memo.get(sub2, [])
            if boxes1 and boxes2:
                # Try H-cut: stack vertically
                for w1, h1, t1 in boxes1:
                    for w2, h2, t2 in boxes2:
                        w = max(w1, w2)
                        h = h1 + h2 + GAP
                        if w <= MAX_DIM and h <= MAX_DIM:
                            cand_boxes.append((w, h, ('H', t1, t2)))
                        w_v = w1 + w2 + GAP
                        h_v = max(h1, h2)
                        if w_v <= MAX_DIM and h_v <= MAX_DIM:
                            cand_boxes.append((w_v, h_v, ('V', t1, t2)))
        sub = (sub - 1) & mask
    memo[mask] = pareto_filter(cand_boxes)
    if len(bits) >= 7:
        print(f"Mask len {len(bits)}, count: {len(memo[mask])}")

all_mask = (1 << 9) - 1
print(f"Final full mask (len 9) valid Pareto boxes count: {len(memo.get(all_mask, []))}")
for w, h, t in memo.get(all_mask, []):
    print(f"Found slicing floorplan! W={w:.2f}, H={h:.2f}, max_dim={max(w, h):.2f}")
