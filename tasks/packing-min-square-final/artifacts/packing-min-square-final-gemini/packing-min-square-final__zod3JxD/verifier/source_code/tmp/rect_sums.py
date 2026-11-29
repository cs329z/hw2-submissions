# If we treat the 9 items as rectangles:
# Dimensions available:
# C: 85x76 or 76x85
# S: 84x50 or 50x84
# K: 68x54 or 54x68
# Total: 3 C, 5 S, 1 K.

# Is there ANY combination of items along a single dimension (width or height) that sums to > 214.5?
# In any slicing or sequence pair:
# Look at the widths:
# If there are 3 columns, each column must contain some items.
# Min width of C is 76.
# Min width of S is 50.
# Min width of K is 54.
# If a row spans 3 items across the box:
# 76 + 50 + 50 = 176 <= 214.5
# 76 + 76 + 50 = 202 <= 214.5
# 76 + 84 + 50 = 210 <= 214.5
# 76 + 85 + 50 = 211 <= 214.5
# 76 + 84 + 54 = 214 <= 214.5!
# 85 + 76 + 54 = 215 > 214.5!
# 84 + 84 + 50 = 218 > 214.5!
# 85 + 84 + 50 = 219 > 214.5!
