"""Time Order.validate_many for one copy of recordkit.

    python timing.py <dir containing recordkit> <seed> <n> <repeat>

Prints the best wall time in seconds. Each repeat validates a fresh deep copy
of the batch so that no result can be reused across repeats.
"""

from __future__ import annotations

import copy
import gc
import os
import sys
import time

sys.path.insert(0, sys.argv[1])
sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), "hidden_bench"))

from workload import Order, make_records  # noqa: E402

seed, n, repeat = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
master = make_records(n, seed)
Order.validate_many(make_records(50, seed + 99))  # build validator outside timing
best = float("inf")
for _ in range(repeat):
    batch = copy.deepcopy(master)
    gc.collect()
    t0 = time.perf_counter()
    Order.validate_many(batch)
    best = min(best, time.perf_counter() - t0)
print(f"{best:.6f}")
