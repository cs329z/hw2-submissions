import sys, time

# Can 3 of (85x76), 5 of (84x50), 1 of (68x54) fit in 214.5 x 214.5?
# Let's test using an integer linear program formulation or simple branch and bound!
# With box 214.5:
# Area sum = 44,052.
# Box area = 46,010.25.
# Total slack = 1,958.
# That is an average waste of only 217 mm2 per item!
