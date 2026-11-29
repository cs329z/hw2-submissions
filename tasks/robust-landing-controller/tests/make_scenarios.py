"""Generate the hidden evaluation scenarios (tests/scenarios.json).

The set has two parts:
  * every corner of the envelope: each of ten parameters is set to the minimum
    or the maximum of its range (all 1024 combinations), and the initial tilt,
    the tilt rate and the noise seed are random;
  * 200 flights drawn uniformly from the envelope.

    python3 make_scenarios.py > scenarios.json
"""

import itertools
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lander as L  # noqa: E402

N_RANDOM = 200
CORNER_KEYS = ["x0", "y0", "vx0", "vy0", "fuel0", "dry_mass_factor", "thrust_factor", "drag_area", "wind", "gust"]


def main() -> None:
    rng = random.Random(329_2026)
    flights = []
    for i, combo in enumerate(itertools.product([0, 1], repeat=len(CORNER_KEYS))):
        d = {name: rng.uniform(lo, hi) for name, (lo, hi) in L.ENVELOPE.items()}
        for key, side in zip(CORNER_KEYS, combo):
            d[key] = L.ENVELOPE[key][side]
        flights.append({"id": f"corner-{i:04d}", **d, "seed": rng.randrange(2**31)})
    for i in range(N_RANDOM):
        flights.append({"id": f"random-{i:03d}", **L.sample_scenario(rng).to_dict()})
    json.dump(flights, sys.stdout, indent=1)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
