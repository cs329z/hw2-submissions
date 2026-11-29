import sys; sys.path.insert(0, '/app')
import json
from shapely.geometry import Polygon
from geometry import transform

# cable-clip: width 68, height 54. Notch: [18, 68] x [14, 40] -> 50 wide, 26 high
# fork-bracket: width 76, height 57. Stem: [29, 47] x [16, 57] -> 18 wide, 41 long
# In baseline: fork-bracket is rotated 90 deg -> stem is width 41, height 18!
# Notice: fork stem is 41 x 18. Cable-clip notch is 50 x 26.
# 41 <= 50, and 18 <= 26!
# So the stem of fork-bracket fits INSIDE the notch of cable-clip!
print("Stem fits inside notch with 9mm in x and 8mm in y clearance!")

# Stepped link:
# Lower step: [0, 55] x [0, 18] and [0, 29] x [18, 32]
# Upper step: [29, 84] x [18, 50]
# What if two stepped links are paired up?
# (x, y) and (180 deg rotated):
# (84-x, 50-y):
# Lower step becomes upper notch!
p_step = Polygon([
    (0,4), (4,0), (51,0), (55,4), (55,18), (80,18), (84,22), (84,46),
    (80,50), (33,50), (29,46), (29,32), (4,32), (0,28)
])
print("Step area:", p_step.area)
print("Step bounds:", p_step.bounds)

