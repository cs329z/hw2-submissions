import sys

# Rectangles:
# 3 of size (85, 76)
# 5 of size (84, 50)
# 1 of size (68, 54)

# Can we pack them into a square of side <= 214.5?
target = 214.5

# Let's check areas:
rects = [
    (85, 76), (85, 76), (85, 76),
    (84, 50), (84, 50), (84, 50), (84, 50), (84, 50),
    (68, 54)
]
total_area = sum(w*h for w, h in rects)
print(f"Total bounding box area of rectangles: {total_area}")
print(f"Target square area: {target**2:.1f}")
print(f"Area ratio: {total_area / target**2:.3f}")
