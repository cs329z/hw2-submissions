import json

# If bottom row is:
# [0, 85]: cable-clip-1 + fork-bracket-1 (height 76)
# [85, 135]: stepped-link-4 (rot 90, height 84)
# [135, 185]: stepped-link-1 (rot 90, height 84)
# Total width: 185 mm!
# Total height of bottom row: 84 mm!

# Then remaining height available:
# 214.5 - 84.15 = 130.35 mm!

# What parts are left to place in the top area (y from 84.15 to 214.5, x from 0 to 214.5)?
# Leftover parts:
# 2 pairs: (cable-clip-2 + fork-bracket-2), (cable-clip-3 + fork-bracket-3)
# 1 clip: cable-clip-4
# 3 links: stepped-link-2, stepped-link-3, stepped-link-5
