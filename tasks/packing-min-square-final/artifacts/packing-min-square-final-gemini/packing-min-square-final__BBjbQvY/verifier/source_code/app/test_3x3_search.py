import itertools

# We have:
# 3 pairs of type 'P'
# 1 clip of type 'C'
# 5 links of type 'L'
item_types = ['P', 'P', 'P', 'C', 'L', 'L', 'L', 'L', 'L']

orientations = {
    'P': [(85, 76), (76, 85)], # (w, h)
    'C': [(68, 54), (54, 68)],
    'L': [(84, 50), (50, 84)]
}

# Unique permutations of item_types in 9 positions (0..8)
unique_perms = set(itertools.permutations(item_types))
print(f"Total unique type arrangements in 3x3: {len(unique_perms)}")

valid_configs = []
for perm in unique_perms:
    # 3x3 grid:
    # row 0: perm[0], perm[1], perm[2]
    # row 1: perm[3], perm[4], perm[5]
    # row 2: perm[6], perm[7], perm[8]
    
    # Each item has 2 orientations
    for o0 in orientations[perm[0]]:
     for o1 in orientations[perm[1]]:
      for o2 in orientations[perm[2]]:
       if o0[0] + o1[0] + o2[0] + 0.3 > 214.5: continue
       for o3 in orientations[perm[3]]:
        for o4 in orientations[perm[4]]:
         for o5 in orientations[perm[5]]:
          if o3[0] + o4[0] + o5[0] + 0.3 > 214.5: continue
          for o6 in orientations[perm[6]]:
           if o0[1] + o3[1] + o6[1] + 0.3 > 214.5: continue
           for o7 in orientations[perm[7]]:
            if o1[1] + o4[1] + o7[1] + 0.3 > 214.5: continue
            for o8 in orientations[perm[8]]:
             if o6[0] + o7[0] + o8[0] + 0.3 > 214.5: continue
             if o2[1] + o5[1] + o8[1] + 0.3 > 214.5: continue
             valid_configs.append((perm, (o0, o1, o2, o3, o4, o5, o6, o7, o8)))
             if len(valid_configs) <= 5:
                 print("Found a valid 3x3 configuration!")
                 for r in range(3):
                     row = [(perm[3*r+c], [o0,o1,o2,o3,o4,o5,o6,o7,o8][3*r+c]) for c in range(3)]
                     print(f"  Row {r}: {row}")

print(f"Total valid 3x3 configurations: {len(valid_configs)}")
