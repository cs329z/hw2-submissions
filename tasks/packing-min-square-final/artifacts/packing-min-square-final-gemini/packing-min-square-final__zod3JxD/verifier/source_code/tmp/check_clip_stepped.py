import sys; sys.path.insert(0, '/app')
import json
from shapely.geometry import Polygon
from shapely.affinity import translate, rotate
from geometry import transform

# In baseline, what about cable-clip-4 and stepped-link-1?
# cable-clip-4: [161.30, 215.30] x [84.15, 152.15] (width 54, height 68)
# stepped-link-1: [169.30, 219.30] x [0, 84] (width 50, height 84)
# stepped-link-2: [135.30, 219.30] x [152.30, 202.30] (width 84, height 50)

# Notice:
# stepped-link-5: [0, 50] x [135.30, 219.30] (width 50, height 84)
# stepped-link-3: [0, 84] x [76.15, 126.15] (width 84, height 50)
# stepped-link-4: [85.15, 169.15] x [0, 50] (width 84, height 50)

# Total 5 stepped-links:
# sl-4: 84 x 50
# sl-1: 50 x 84
# sl-3: 84 x 50
# sl-5: 50 x 84
# sl-2: 84 x 50
# 3 are horizontal (84 x 50), 2 are vertical (50 x 84)!
# And 3 compound units (clip+fork): each 85 x 76 (or 76 x 85)!
# And 1 extra cable-clip (cable-clip-4): 54 x 68!

print("3 compound units (85x76)")
print("5 stepped links (84x50)")
print("1 cable clip (68x54)")
