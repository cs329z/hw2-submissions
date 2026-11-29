import sys, time, random

# 9 items:
# 3 C: size 85x76
# 5 S: size 84x50
# 1 K: size 68x54

# Let's test if there is any partition of the 214.5 x 214.5 square!
# Look at the areas:
# 3 * 85 * 76 = 19380
# 5 * 84 * 50 = 21000
# 1 * 68 * 54 = 3672
# Sum = 44052.
# 214.5^2 = 46010.25.
# Total empty space is only 1958 mm2! (about 4.2% slack).

# What slicing structures (guillotine trees) are possible for 9 rectangles?
# Any slicing tree has a root that cuts either horizontally (H) or vertically (V).
# Let's write a recursive slicing tree solver!

class Rect:
    def __init__(self, w, h, name):
        self.w = w
        self.h = h
        self.name = name

# A slice can be:
# H-cut: top part and bottom part. Total height = H1 + H2 + GAP, Total width = max(W1, W2).
# V-cut: left part and right part. Total width = W1 + W2 + GAP, Total height = max(H1, H2).

GAP = 0.12

# But not all packings are slicing packings (e.g. pinwheel).
# However, 95% of practical floorplans are slicing or almost slicing!
