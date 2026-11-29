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

# Simulated annealing with random restarts
best_side = 1e9
best_sol = None

t_start = time.time()
restarts = 0

while time.time() - t_start < 20: # 20 seconds
    restarts += 1
    p = list(range(n)); random.shuffle(p)
    m = list(range(n)); random.shuffle(m)
    orients = [random.randint(0, 1) for _ in range(n)]
    
    curr_side, _, _, _, _, _, _ = evaluate(p, m, orients)
    T = 10.0
    for step in range(2000):
        # neighbor move:
        move_type = random.randint(0, 2)
        new_p = list(p)
        new_m = list(m)
        new_or = list(orients)
        if move_type == 0:
            # swap two in p
            i, j = random.sample(range(n), 2)
            new_p[i], new_p[j] = new_p[j], new_p[i]
        elif move_type == 1:
            # swap two in m
            i, j = random.sample(range(n), 2)
            new_m[i], new_m[j] = new_m[j], new_m[i]
        else:
            # flip orientation
            i = random.randint(0, n - 1)
            new_or[i] ^= 1
            
        side, tw, th, x, y, w, h = evaluate(new_p, new_m, new_or)
        delta = side - curr_side
        if delta < 0 or random.random() < math.exp(-delta / max(T, 1e-4)):
            p, m, orients = new_p, new_m, new_or
            curr_side = side
            if side < best_side:
                best_side = side
                best_sol = (side, tw, th, list(x), list(y), list(w), list(h), list(orients))
                print(f"[{time.time()-t_start:.1f}s] New best: side={side:.2f} (W={tw:.2f}, H={th:.2f})")
                if side <= TARGET:
                    print("REACHED TARGET!")
                    break
        T *= 0.995
    if best_side <= TARGET:
        break

print(f"Done. Restarts: {restarts}, Best side: {best_side:.4f}")
if best_sol:
    side, tw, th, x, y, w, h, orients = best_sol
    for i in range(n):
        print(f"Item {i} ({items[i]}): pos=({x[i]:.2f}, {y[i]:.2f}), size=({w[i]:.2f}, {h[i]:.2f})")
