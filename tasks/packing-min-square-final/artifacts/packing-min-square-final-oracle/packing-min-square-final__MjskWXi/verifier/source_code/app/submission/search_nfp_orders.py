import time
import random
import sys
sys.path.append('/tmp')
from nfp_pack_solver import try_pack, inst_ids, inst_types, problem, score, rotations

# Try random orderings and random rotations
random.seed(42)

best_side = 999.0
best_placements = None

t0 = time.time()
attempts = 0
successes = 0

while time.time() - t0 < 30.0:
    attempts += 1
    # Random permutation of inst_ids
    perm = list(inst_ids)
    random.shuffle(perm)
    # Random rotations
    order = [(pid, random.choice(rotations)) for pid in perm]
    
    # Try packing within 214.5
    res = try_pack(order, max_side=214.5)
    if res is not None:
        successes += 1
        sc = score(problem, {'placements': res})
        if sc.get('valid'):
            side = sc.get('occupied_square_side_mm')
            print(f"[{time.time()-t0:.1f}s] Attempt {attempts}: VALID! Side: {side:.4f}, reward: {sc.get('reward'):.4f}, full_credit: {sc.get('full_credit')}")
            if side < best_side:
                best_side = side
                best_placements = res
                if sc.get('full_credit'):
                    print("REACHED FULL CREDIT TARGET!")
                    break

print(f"Total attempts: {attempts}, successes: {successes}, best side: {best_side}")
if best_placements:
    import json
    with open('/tmp/candidate_full.json', 'w') as f:
        json.dump({'placements': best_placements}, f, indent=2)
