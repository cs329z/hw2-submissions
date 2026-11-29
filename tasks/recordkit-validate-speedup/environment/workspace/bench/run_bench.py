"""Time Order.validate_many on a synthetic batch.

    python bench/run_bench.py [--n 20000] [--repeat 5] [--seed 0]
"""

from __future__ import annotations

import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

from workload import Order, make_records  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--n", type=int, default=20000)
    p.add_argument("--repeat", type=int, default=5)
    p.add_argument("--seed", type=int, default=0)
    args = p.parse_args()

    records = make_records(args.n, args.seed)
    Order.validate_many(records[:10])  # warm-up / build validator
    times = []
    for _ in range(args.repeat):
        t0 = time.perf_counter()
        results = Order.validate_many(records)
        times.append(time.perf_counter() - t0)
    invalid = sum(1 for r in results if not isinstance(r, dict))
    best = min(times)
    print(f"records={args.n} invalid={invalid} best={best:.4f}s per_record={best / args.n * 1e6:.2f}us")


if __name__ == "__main__":
    main()
