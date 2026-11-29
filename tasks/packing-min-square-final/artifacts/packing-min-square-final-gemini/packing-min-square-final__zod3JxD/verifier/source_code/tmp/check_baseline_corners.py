import sys, time

# In standard corner points, rects are aligned to other rects' right or top edge.
# But what if an item is aligned to the RIGHT edge of the box (x = BOX - w) or TOP edge of the box (y = BOX - h)?
# In baseline:
# stepped-link-1: x in [169.30, 219.30], right-aligned to BOX!
# stepped-link-2: x in [135.30, 219.30], right-aligned to BOX!
# stepped-link-5: y in [135.30, 219.30], top-aligned to BOX!

# Let's add BOX - w to x candidates, and BOX - h to y candidates!
