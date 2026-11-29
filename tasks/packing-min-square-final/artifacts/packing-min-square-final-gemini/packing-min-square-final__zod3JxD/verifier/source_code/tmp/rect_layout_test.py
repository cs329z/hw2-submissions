import sys, time

# Let's test this layout:
# Column 1 (x in [0, 85]):
# y in [0, 76]: C1 (85 x 76)
# y in [76.15, 126.15]: S3 (84 x 50)
# y in [126.3, 202.3]: C2 (85 x 76) -> Wait! 126.3 + 76 = 202.3 <= 214.5!
# What about x? C1 is 85 wide, S3 is 84 wide, C2 is 85 wide!
# All three are in x in [0, 85]!
# And their total height is 202.3 mm <= 214.5 mm!
print("Column 1 fits in x=[0, 85], y=[0, 202.3]!")

# Now what remains to be placed?
# We used: C1, C2, S3.
# Remaining parts:
# C3: 85 x 76 (or 76 x 85)
# S1, S2, S4, S5: 4 of (84 x 50)
# K: 1 of (68 x 54)
# And the remaining area is x in [85.15, 214.5], y in [0, 214.5]!
# That remaining area has width = 214.5 - 85.15 = 129.35 mm!
# Height = 214.5 mm!
# Can we fit C3, 4 S's, and K in a 129.35 x 214.5 rectangle?!
print(f"Remaining box: 129.35 x 214.5")
