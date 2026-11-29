import sys, time

# In previous search, the item order was FIXED: C0, C1, C2, S0, S1, S2, S3, S4, K0.
# But what if items are placed in different orders?
# In our sequence-pair search earlier, it found side = 218.21!
# Why did MaxRects not find 218.21?
# Because bottom-left heuristic with fixed item order only explores one sequence!
# But sequence-pair explores all sequences and found 218.21!
