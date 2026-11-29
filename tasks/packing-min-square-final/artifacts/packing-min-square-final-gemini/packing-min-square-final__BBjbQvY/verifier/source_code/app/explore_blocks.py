import json

# Let's inspect the baseline coordinates and see what each part's bounding box is:
# 12 parts:
# cable-clip: 68x54
# fork-bracket: 76x57
# stepped-link: 84x50
#
# Interlocking pair:
# clip(0 deg) + fork(90 deg) -> bounds 84.1 x 76
# Or rotated 90 deg -> bounds 76 x 84.1
#
# Leftover parts:
# 1 cable-clip: 68x54 or 54x68
# 5 stepped-links: 84x50 or 50x84

# Can we pack:
# 3 rectangles of 84.1 x 76 (or 76 x 84.1)
# 1 rectangle of 54 x 68 (or 68 x 54)
# 5 rectangles of 84 x 50 (or 50 x 84)
# into a 214.5 x 214.5 square?!
# Note: if the BOUNDING BOXES of the 9 items don't overlap, the actual polygons certainly don't overlap!
# And they already have the 0.1 mm clearance inside the pairs!
# Let's check: Can 9 simple rectangles fit into 214.5 x 214.5?
