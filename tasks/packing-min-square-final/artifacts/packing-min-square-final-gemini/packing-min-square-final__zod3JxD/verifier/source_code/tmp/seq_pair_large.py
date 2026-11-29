import sys, time, random, math, json

GAP = 0.11 # safe gap
dims = {
    'C': [(85.0, 76.0), (76.0, 85.0)],
    'S': [(84.0, 50.0), (50.0, 84.0)],
    'K': [(68.0, 54.0), (54.0, 68.0)],
}

items = ['C', 'C', 'C', 'S', 'S', 'S', 'S', 'S', 'K']
n = len(items)

def evaluate(p, m, orients):
    pos_p = [0] * n
    pos_m = [0] * n
    for i, x in enumerate(p): pos_p[x] = i
    for i, x in enumerate(m): pos_m[x] = i
    
    w = [dims[items[i]][orients[i]][0] for i in range(n)]
    h = [dims[items[i]][orients[i]][1] for i in range(n)]
    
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

# Exhaustive / branch and bound over distinct sequence pairs?
# 504 * 504 = 254,016 pairs of permutations.
# For each pair, can we find optimal orientations?
# Notice: 254,016 pairs * 512 = 1.3e8.
# If we test 254,016 pairs, with Greedy Orientation choice:
