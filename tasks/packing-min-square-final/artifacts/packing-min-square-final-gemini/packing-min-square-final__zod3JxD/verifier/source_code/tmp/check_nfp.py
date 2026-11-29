import sys; sys.path.insert(0, '/app')
import json
from shapely.geometry import Polygon
from shapely.affinity import translate, rotate
from geometry import transform

# In baseline, the 3 clip+fork pairs are:
# Pair 1:
# cable-clip-1: (x=0, y=14, theta=0)
# fork-bracket-1: (x=85, y=0, theta=90)
# Bounds of pair 1:
# clip: [0, 68] x [14, 68]
# fork: [28, 85] x [0, 76]
# Union bounding box of pair 1: [0, 85] x [0, 76]. (85 x 76)

# Pair 2:
# cable-clip-3: (x=147.15, y=50.15, theta=90)
# fork-bracket-3: (x=161.15, y=135.15, theta=180)
# clip: [93.15, 147.15] x [50.15, 118.15]
# fork: [85.15, 161.15] x [78.15, 135.15]
# Union bbox: [85.15, 161.15] x [50.15, 135.15]. (76 x 85) - exactly the same pair rotated 90 degrees!

# Pair 3:
# cable-clip-2: (x=50.15, y=149.30, theta=0)
# fork-bracket-2: (x=135.15, y=135.30, theta=90)
# clip: [50.15, 118.15] x [149.30, 203.30]
# fork: [78.15, 135.15] x [135.30, 211.30]
# Union bbox: [50.15, 135.15] x [135.30, 211.30]. (85 x 76) - again the exact same pair!

print("All 3 clip-fork pairs are identical compound units of size 85 x 76!")
