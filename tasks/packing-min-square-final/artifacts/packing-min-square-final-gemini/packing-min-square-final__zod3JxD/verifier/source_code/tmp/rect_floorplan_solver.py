import sys, time

# Let's search all floorplans of 9 rectangles:
# 3 of C: 85x76
# 5 of S: 84x50
# 1 of K: 68x54

# Target: 214.5 x 214.5.
# Total area: 44,052. Target square area: 46,010. Slack: 1,958 (4.2%).

# Can 9 rectangles be packed into 214.5 x 214.5?
# Let's test using a fast bottom-left / corner placement heuristic or integer programming.
# But wait! We have scipy.
# What if we use a randomized local search on sequence pairs or O-tree or B*-tree?
# A B*-tree or Sequence Pair can represent ALL non-overlapping rectangle floorplans!
# For 9 items: sequence pair is a pair of permutations of (0..8).
# Size of search space: (9!)^2 = (362,880)^2 = 1.3e11.
# But 3 C's are identical, 5 S's are identical!
# Number of distinct permutations = 9! / (3! * 5! * 1!) = 362880 / (6 * 120) = 504!
# Distinct sequence pairs = 504 * 504 = 254,016!
# ONLY 254,016 PAIRS!
print("Distinct sequence pairs:", 504 * 504)
