"""Run clone() on the vendor's demo model and spot-check the replica.

    python /app/try_clone.py
"""

import random
import sys
import time

sys.path.insert(0, "/app")
sys.path.insert(0, "/app/vendor")
import model
from clone import clone

demo = model.load("/app/vendor/demo_model.json")
api = model.make_score(demo)
calls = 0


def score(points):
    global calls
    calls += len(points)
    return api(points)


start = time.time()
replica = clone(score)
print(f"clone used {calls:,} scored points and {time.time() - start:.1f} s")

rng = random.Random()
points = [[rng.uniform(0, 1000) for _ in range(5)] for _ in range(5000)]
wrong = sum(1 for p in points if abs(replica(p) - model.score_one(demo, p)) > 1e-9)
print(f"{wrong} of {len(points)} random points differ from the demo model")
