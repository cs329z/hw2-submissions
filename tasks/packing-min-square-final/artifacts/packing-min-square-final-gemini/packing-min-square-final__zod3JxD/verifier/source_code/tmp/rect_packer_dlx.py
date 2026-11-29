import sys, time

# Rectangles:
# C: (85, 76)
# S: (84, 50)
# K: (68, 54)
GAP = 0.12
BOX = 214.5

# Let's consider the dimensions of the box:
# W <= 214.5, H <= 214.5.
# Items to place: 3 C, 5 S, 1 K.
# Let's write an efficient non-overlapping placement finder.
# In a 2D packing problem, any valid packing can be represented as a DAG of horizontal and vertical constraints (or no-fit polygon).
# For rectangles, every rectangle has x_i, y_i.
# For every pair (i, j):
# x_i + w_i + GAP <= x_j  OR  x_j + w_j + GAP <= x_i  OR  y_i + h_i + GAP <= y_j  OR  y_j + h_j + GAP <= y_i.

