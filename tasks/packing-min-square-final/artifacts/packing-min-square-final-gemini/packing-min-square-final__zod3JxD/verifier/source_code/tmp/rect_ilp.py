# Let's write a python search for non-overlapping rectangle packing of these 9 rectangles:
# Rectangles to pack into [0, W] x [0, H] where W <= 214.5 and H <= 214.5.
# With at least 0.1 gap between rectangles:
# Let's expand each rectangle by 0.1 (i.e. w + 0.1, h + 0.1), and pack into 214.6 x 214.6!

rects = [
    ('C1', [85.1, 76.1], [76.1, 85.1]),
    ('C2', [85.1, 76.1], [76.1, 85.1]),
    ('C3', [85.1, 76.1], [76.1, 85.1]),
    ('S1', [84.1, 50.1], [50.1, 84.1]),
    ('S2', [84.1, 50.1], [50.1, 84.1]),
    ('S3', [84.1, 50.1], [50.1, 84.1]),
    ('S4', [84.1, 50.1], [50.1, 84.1]),
    ('S5', [84.1, 50.1], [50.1, 84.1]),
    ('C4', [68.1, 54.1], [54.1, 68.1]),
]

print("Ready to search floorplans")
