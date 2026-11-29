import sys; sys.path.insert(0, '/app')
import json
from geometry import transform, verify
from variant_check import score

problem = json.load(open('/app/problem.json'))

# Item 0 (C): pos=(0.00, 126.24), size=(76.00, 85.00)
# Item 1 (C): pos=(0.00, 50.12), size=(85.00, 76.00)
# Item 2 (C): pos=(126.24, 138.24), size=(85.00, 76.00)
# Item 3 (S): pos=(168.24, 0.00), size=(50.00, 84.00)
# Item 4 (S): pos=(85.12, 50.12), size=(50.00, 84.00)
# Item 5 (S): pos=(76.12, 134.24), size=(50.00, 84.00)
# Item 6 (S): pos=(0.00, 0.00), size=(84.00, 50.00)
# Item 7 (S): pos=(84.12, 0.00), size=(84.00, 50.00)
# Item 8 (K): pos=(135.24, 84.12), size=(68.00, 54.00)

# Let's map compound unit C (size 85x76 or 76x85) to its clip + fork:
# In baseline:
# C (size 85x76):
#   clip: x=0, y=14, rot=0 (bounds [0, 68] x [14, 68])
#   fork: x=85, y=0, rot=90 (bounds [28, 85] x [0, 76])
# If placed at (X, Y):
#   clip: x = X, y = Y + 14, rot = 0
#   fork: x = X + 85, y = Y, rot = 90
# C (size 76x85):
#   clip: rot=90, fork: rot=180
# In baseline:
#   clip: x=147.15, y=50.15, rot=90 (bounds [93.15, 147.15] x [50.15, 118.15], width 54, height 68)
#   fork: x=161.15, y=135.15, rot=180 (bounds [85.15, 161.15] x [78.15, 135.15], width 76, height 57)
# Notice: relative to X=85.15, Y=50.15:
#   clip: x = X + 62, y = Y, rot = 90
#   fork: x = X + 76, y = Y + 85, rot = 180

# S (size 84x50):
#   stepped-link: rot=0, x=X, y=Y
# S (size 50x84):
#   stepped-link: rot=90, x=X+50, y=Y

# K (size 68x54):
#   cable-clip: rot=0, x=X, y=Y
# K (size 54x68):
#   cable-clip: rot=90, x=X+54, y=Y

placements = [
    # Item 0 (C, 76x85) at (0.00, 126.24) -> cable-clip-3, fork-bracket-3
    {'id': 'cable-clip-3', 'x': 0.0 + 62.0, 'y': 126.24, 'theta_deg': 90.0},
    {'id': 'fork-bracket-3', 'x': 0.0 + 76.0, 'y': 126.24 + 85.0, 'theta_deg': 180.0},
    
    # Item 1 (C, 85x76) at (0.00, 50.12) -> cable-clip-1, fork-bracket-1
    {'id': 'cable-clip-1', 'x': 0.0, 'y': 50.12 + 14.0, 'theta_deg': 0.0},
    {'id': 'fork-bracket-1', 'x': 0.0 + 85.0, 'y': 50.12, 'theta_deg': 90.0},
    
    # Item 2 (C, 85x76) at (126.24, 138.24) -> cable-clip-2, fork-bracket-2
    {'id': 'cable-clip-2', 'x': 126.24, 'y': 138.24 + 14.0, 'theta_deg': 0.0},
    {'id': 'fork-bracket-2', 'x': 126.24 + 85.0, 'y': 138.24, 'theta_deg': 90.0},
    
    # Item 3 (S, 50x84) at (168.24, 0.00) -> stepped-link-1
    {'id': 'stepped-link-1', 'x': 168.24 + 50.0, 'y': 0.00, 'theta_deg': 90.0},
    
    # Item 4 (S, 50x84) at (85.12, 50.12) -> stepped-link-4
    {'id': 'stepped-link-4', 'x': 85.12 + 50.0, 'y': 50.12, 'theta_deg': 90.0},
    
    # Item 5 (S, 50x84) at (76.12, 134.24) -> stepped-link-5
    {'id': 'stepped-link-5', 'x': 76.12 + 50.0, 'y': 134.24, 'theta_deg': 90.0},
    
    # Item 6 (S, 84x50) at (0.00, 0.00) -> stepped-link-2
    {'id': 'stepped-link-2', 'x': 0.00, 'y': 0.00, 'theta_deg': 0.0},
    
    # Item 7 (S, 84x50) at (84.12, 0.00) -> stepped-link-3
    {'id': 'stepped-link-3', 'x': 84.12, 'y': 0.00, 'theta_deg': 0.0},
    
    # Item 8 (K, 68x54) at (135.24, 84.12) -> cable-clip-4
    {'id': 'cable-clip-4', 'x': 135.24, 'y': 84.12, 'theta_deg': 0.0},
]

ans = {'placements': placements}
res = score(problem, ans)
print("Score:", res)
