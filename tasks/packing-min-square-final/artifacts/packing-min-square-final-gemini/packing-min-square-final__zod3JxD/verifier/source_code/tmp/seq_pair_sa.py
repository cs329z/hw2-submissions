import sys, time, random, math

GAP = 0.12
TARGET = 214.5

dims = {
    'C': [(85.0, 76.0), (76.0, 85.0)],
    'S': [(84.0, 50.0), (50.0, 84.0)],
    'K': [(68.0, 54.0), (54.0, 68.0)],
}

items = ['C', 'C', 'C', 'S', 'S', 'S', 'S', 'S', 'K']
n = len(items)

def evaluate(p, m, orients):
    # p is permutation (Gamma+), m is permutation (Gamma-)
    # orients is list of 0 or 1 for each item
    # precompute index in p and m
    pos_p = [0] * n
    pos_m = [0] * n
    for i, x in enumerate(p): pos_p[x] = i
    for i, x in enumerate(m): pos_m[x] = i
    
    w = [dims[items[i]][orients[i]][0] for i in range(n)]
    h = [dims[items[i]][orients[i]][1] for i in range(n)]
    
    # x coords in order of Gamma+ (or topological sort):
    # i is before j in both p and m => i left of j
    # So we can compute x along m:
    x = [0.0] * n
    for j in m:
        max_x = 0.0
        for i in range(n):
            if i != j and pos_p[i] < pos_p[j] and pos_m[i] < pos_m[j]:
                val = x[i] + w[i] + GAP
                if val > max_x: max_x = val
        x[j] = max_x
        
    y = [0.0] * n
    for j in m:
        max_y = 0.0
        for i in range(n):
            if i != j and pos_p[i] > pos_p[j] and pos_m[i] < pos_m[j]:
                val = y[i] + h[i] + GAP
                if val > max_y: max_y = val
        y[j] = max_y
        
    total_w = max(x[i] + w[i] for i in range(n))
    total_h = max(y[i] + h[i] for i in range(n))
    return max(total_w, total_h), total_w, total_h, x, y, w, h

# Baseline sequence pair:
# Let's test the evaluation speed:
p = list(range(n))
m = list(range(n))
orients = [0] * n
t0 = time.time()
for _ in range(1000):
    evaluate(p, m, orients)
t1 = time.time()
print(f"1000 evals took {t1-t0:.3f}s ({(t1-t0):.6f}s per eval)")
