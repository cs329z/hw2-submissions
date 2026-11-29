import json

# In baseline:
# Let's see: what if we adjust baseline coordinates?
# In baseline:
# min_x = 0, max_x = 219.3
# min_y = 0, max_y = 219.3

# We already found:
# stepped-link-5 can be shifted down: y=135.3 -> y=126.3
# fork-bracket-1 can be shifted left: x=85.0 -> x=84.15
# fork-bracket-2 can be shifted left: x=135.15 -> x=134.30
# fork-bracket-3, cable-clip-3, cable-clip-4 can be shifted left by 1.0 mm:
# This reduced side from 219.30 to 218.30!

# Now what else in baseline can be moved?
# Let's inspect the gaps between all parts in the 218.30 layout!
