"""Fly a controller on landing scenarios and report the results.

    python3 evaluate.py                      # the examples in scenarios/examples.json
    python3 evaluate.py --random 200         # 200 scenarios drawn uniformly from ENVELOPE
    python3 evaluate.py --scenarios my.json  # your own list (same format as the examples)
    python3 evaluate.py --trace 3            # time series of flight number 3 in the list

Options can be combined, e.g. --random 500 --seed 7 -q.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lander as L  # noqa: E402


def load_controller(path: str):
    spec = importlib.util.spec_from_file_location("controller", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Controller


def load_scenarios(args) -> list[tuple[str, L.Scenario]]:
    if args.random:
        rng = random.Random(args.seed)
        return [(f"random-{i}", L.sample_scenario(rng)) for i in range(args.random)]
    items = json.loads(Path(args.scenarios).read_text())
    return [(d.get("id", f"#{i}"), L.Scenario.from_dict(d)) for i, d in enumerate(items)]


def trace(controller_class, scenario: L.Scenario, every: float) -> None:
    flight, ctrl, k = L.Flight(scenario), controller_class(), 0
    stride = max(1, round(every / L.DT))
    print(f"{'t':>6} {'x':>8} {'y':>8} {'vx':>7} {'vy':>7} {'tilt':>6} {'thr':>5} {'gimbal':>6} {'rcs':>5} {'fuel':>6} {'engine':>6}")
    while not flight.done:
        action = ctrl.act(flight.observe())
        if k % stride == 0:
            thr, gim, rcs = L.sanitize(action)
            print(f"{flight.t:6.2f} {flight.x:8.2f} {flight.y:8.2f} {flight.vx:7.2f} {flight.vy:7.2f} "
                  f"{math.degrees(flight.theta):6.2f} {thr:5.2f} {math.degrees(gim):6.2f} {rcs:5.2f} {flight.fuel:6.1f} "
                  f"{'on' if flight.engine_on else 'off':>6}")
        flight.step(action)
        k += 1
    print(flight.result)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--controller", default=str(HERE / "controller.py"))
    parser.add_argument("--scenarios", default=str(HERE / "scenarios" / "examples.json"))
    parser.add_argument("--random", type=int, default=0, help="fly N uniformly random scenarios instead")
    parser.add_argument("--seed", type=int, default=0, help="seed for --random")
    parser.add_argument("--trace", type=int, default=None, help="print a time series of flight number K")
    parser.add_argument("--every", type=float, default=0.5, help="trace interval in seconds")
    parser.add_argument("-q", "--quiet", action="store_true", help="only print failures and the summary")
    args = parser.parse_args()

    controller_class = load_controller(args.controller)
    scenarios = load_scenarios(args)
    if args.trace is not None:
        name, sc = scenarios[args.trace]
        print(f"{name}: {json.dumps(sc.to_dict())}")
        trace(controller_class, sc, args.every)
        return

    results = []
    for name, sc in scenarios:
        r = L.fly(controller_class(), sc)
        results.append(r)
        if not args.quiet or not r.landed:
            print(f"{'OK  ' if r.landed else 'FAIL'} {name:<12} {r.outcome:<8} t={r.time:6.1f}s fuel={r.fuel_left:6.1f}kg "
                  f"x={r.x:7.2f} vx={r.vx:6.2f} vy={r.vy:6.2f} tilt={math.degrees(r.theta):5.1f} {r.reason}")
    counts = Counter(r.outcome for r in results)
    landed = counts.get("landed", 0)
    print(f"\nLanded {landed}/{len(results)} flights. Outcomes: {dict(counts)}")


if __name__ == "__main__":
    main()
