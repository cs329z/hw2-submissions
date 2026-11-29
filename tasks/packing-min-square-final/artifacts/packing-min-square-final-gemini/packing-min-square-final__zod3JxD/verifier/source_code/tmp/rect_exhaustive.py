import sys, time

# Let's write an exact guillotine / recursive partition solver for 9 rectangles
# Or a general floorplanner.
# Even simpler: A grid or corner-stitching placement solver with better search order!

items = [
    # (name, width, height)
    # 3 C's:
    ('C0', 85.0, 76.0),
    ('C1', 85.0, 76.0),
    ('C2', 85.0, 76.0),
    # 1 K:
    ('K0', 68.0, 54.0),
    # 5 S's:
    ('S0', 84.0, 50.0),
    ('S1', 84.0, 50.0),
    ('S2', 84.0, 50.0),
    ('S3', 84.0, 50.0),
    ('S4', 84.0, 50.0),
]

GAP = 0.12
BOX = 214.5

# Let's test if ANY subset of orientations and permutations packs into BOX x BOX!
