import itertools

# Rectangles to pack:
# 3 pairs: P (84.1 x 76)
# 1 clip: C (68 x 54)
# 5 links: L (84 x 50)

# Total area of bounding boxes:
# 3 * (84.1 * 76) = 3 * 6391.6 = 19174.8
# 1 * (68 * 54) = 3672.0
# 5 * (84 * 50) = 5 * 4200 = 21000.0
# Sum = 19174.8 + 3672 + 21000 = 43846.8 mm^2!
# Target tray area: 214.5 * 214.5 = 46010.25 mm^2!
# Area of bounding boxes IS LESS THAN TRAY AREA!
# 43846.8 <= 46010.25!
print(f"Total bbox area: {43846.8}, Tray area: {214.5**2}")
