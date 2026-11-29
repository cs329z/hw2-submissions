import sys; sys.path.insert(0, '/app')
import json
from geometry import transform, verify
from variant_check import score

problem = json.load(open('/app/problem.json'))
data = json.load(open('/tmp/best_seq_sol.json'))
side, tw, th, xs, ys, ws, hs, orients = data

# items = ['C', 'C', 'C', 'S', 'S', 'S', 'S', 'S', 'K']
# C items:
# C (85x76): clip at (X, Y+14), fork at (X+85, Y, rot=90)
# C (76x85): clip at (X+62, Y, rot=90), fork at (X+76, Y+85, rot=180)
# S items:
# S (84x50): stepped-link at (X, Y, rot=0)
# S (50x84): stepped-link at (X+50, Y, rot=90)
# K item:
# K (68x54): cable-clip at (X, Y, rot=0)
# K (54x68): cable-clip at (X+54, Y, rot=90)

placements = []
c_count = 0
s_count = 0

clip_ids = ['cable-clip-1', 'cable-clip-2', 'cable-clip-3']
fork_ids = ['fork-bracket-1', 'fork-bracket-2', 'fork-bracket-3']
stepped_ids = ['stepped-link-1', 'stepped-link-2', 'stepped-link-3', 'stepped-link-4', 'stepped-link-5']

for i in range(9):
    X, Y = xs[i], ys[i]
    W, H = ws[i], hs[i]
    if i < 3: # C
        c_id = clip_ids[c_count]
        f_id = fork_ids[c_count]
        c_count += 1
        if round(W) == 85 and round(H) == 76:
            placements.append({'id': c_id, 'x': round(X, 4), 'y': round(Y + 14.0, 4), 'theta_deg': 0.0})
            placements.append({'id': f_id, 'x': round(X + 85.0, 4), 'y': round(Y, 4), 'theta_deg': 90.0})
        else: # 76x85
            placements.append({'id': c_id, 'x': round(X + 62.0, 4), 'y': round(Y, 4), 'theta_deg': 90.0})
            placements.append({'id': f_id, 'x': round(X + 76.0, 4), 'y': round(Y + 85.0, 4), 'theta_deg': 180.0})
    elif i < 8: # S
        s_id = stepped_ids[s_count]
        s_count += 1
        if round(W) == 84 and round(H) == 50:
            placements.append({'id': s_id, 'x': round(X, 4), 'y': round(Y, 4), 'theta_deg': 0.0})
        else:
            placements.append({'id': s_id, 'x': round(X + 50.0, 4), 'y': round(Y, 4), 'theta_deg': 90.0})
    else: # K
        if round(W) == 68 and round(H) == 54:
            placements.append({'id': 'cable-clip-4', 'x': round(X, 4), 'y': round(Y, 4), 'theta_deg': 0.0})
        else:
            placements.append({'id': 'cable-clip-4', 'x': round(X + 54.0, 4), 'y': round(Y, 4), 'theta_deg': 90.0})

ans = {'placements': placements}
res = score(problem, ans)
print("Score for 218.21:", res)
