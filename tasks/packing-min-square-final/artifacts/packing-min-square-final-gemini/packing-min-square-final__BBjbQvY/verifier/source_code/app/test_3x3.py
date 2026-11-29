import itertools

# Items:
# 3 Pairs: can be (85, 76) or (76, 85)
# 1 Clip: (68, 54) or (54, 68)
# 5 Links: (84, 50) or (50, 84)

# We want 9 items assigned to a 3x3 grid:
# row_widths[r] = sum of widths in row r <= 214.5
# col_heights[c] = sum of heights in col c <= 214.5 (with gaps, e.g. sum <= 214.0)

items = ['P1', 'P2', 'P3', 'C4', 'L1', 'L2', 'L3', 'L4', 'L5']
item_orientations = {
    'P': [(85, 76), (76, 85)],
    'C': [(68, 54), (54, 68)],
    'L': [(84, 50), (50, 84)]
}

# Let's check if there is ANY assignment of the 9 items to a 3x3 grid
# where row widths <= 214.0 and col heights <= 214.0!
