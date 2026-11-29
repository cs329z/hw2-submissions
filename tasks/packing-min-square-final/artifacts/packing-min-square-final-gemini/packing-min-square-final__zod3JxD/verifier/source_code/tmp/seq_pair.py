import sys, time
from itertools import product, permutations

# Sequence pair:
# (Gamma+, Gamma-)
# If item i is before j in both Gamma+ and Gamma-, then i is to the LEFT of j (x_i + w_i <= x_j).
# If item i is before j in Gamma- and after j in Gamma+, then i is BELOW j (y_i + h_i <= y_j).

# 3 of C (idx 0, 1, 2)
# 5 of S (idx 3, 4, 5, 6, 7)
# 1 of K (idx 8)

# With 9 items, for a fixed sequence pair and fixed orientations,
# x coordinates are longest paths in horizontal DAG:
# x_j = max_{i: (i before j in G+) and (i before j in G-)} (x_i + w_i + GAP)
# y_j = max_{i: (i after j in G+) and (i before j in G-)} (y_i + h_i + GAP)
# Total width = max(x_i + w_i), Total height = max(y_i + h_i).

# But wait! For each item, there are 2 orientations:
# 3 C's: (85, 76) or (76, 85)
# 5 S's: (84, 50) or (50, 84)
# 1 K:   (68, 54) or (54, 68)
# Total orientation combinations: 2^9 = 512.
# 254,016 * 512 = 1.3e8 (might take a few minutes if naive, but with pruning very fast!)

GAP = 0.12
BOX = 214.5
