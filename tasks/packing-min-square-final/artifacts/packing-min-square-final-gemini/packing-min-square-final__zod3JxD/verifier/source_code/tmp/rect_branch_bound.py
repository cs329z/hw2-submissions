import sys, time

# 9 items:
# 0, 1, 2: C (compound clip+fork): orientations (85.1, 76.1) or (76.1, 85.1)
# 3, 4, 5, 6, 7: S (stepped link): orientations (84.1, 50.1) or (50.1, 84.1)
# 8: C4 (cable clip): orientations (68.1, 54.1) or (54.1, 68.1)

items = [
    ('C', [(85.1, 76.1), (76.1, 85.1)]),
    ('C', [(85.1, 76.1), (76.1, 85.1)]),
    ('C', [(85.1, 76.1), (76.1, 85.1)]),
    ('S', [(84.1, 50.1), (50.1, 84.1)]),
    ('S', [(84.1, 50.1), (50.1, 84.1)]),
    ('S', [(84.1, 50.1), (50.1, 84.1)]),
    ('S', [(84.1, 50.1), (50.1, 84.1)]),
    ('S', [(84.1, 50.1), (50.1, 84.1)]),
    ('C4', [(68.1, 54.1), (54.1, 68.1)]),
]

# Can we pack them into target W=214.6, H=214.6?
# We can use skyline / bottom-left / guillotine placement with branch and bound!

