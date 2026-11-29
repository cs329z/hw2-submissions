"""Run /app/controller.py in a practice scenario and print the result.

    python run_job.py [--controller controller.py] [--seed 0] [--noise on|off]
                      [--kitchen default|path.yaml] [--objects breakfast.yaml]

--objects: a YAML file like breakfast.yaml: `objects:` and optionally `start:`, `map_objects:` (a stale map) and
`disturbances:` (people in the kitchen).
"""

import argparse
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import harness  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("--controller", default=str(HERE / "controller.py"))
parser.add_argument("--seed", type=int, default=0)
parser.add_argument("--noise", choices=["on", "off"], default="on")
parser.add_argument("--kitchen", default="default")
parser.add_argument("--objects", default=str(HERE / "breakfast.yaml"))
args = parser.parse_args()

spec = yaml.safe_load(Path(args.objects).read_text())
result = harness.run_episode(args.controller, args.kitchen, spec["objects"], args.seed,
                             noise=None if args.noise == "on" else {}, start=spec.get("start"),
                             map_objects=spec.get("map_objects"), disturbances=spec.get("disturbances"))  # fmt: skip
print("\n".join(result["final_state"]))
print()
print(f"sim time: {result['sim_time_s']} s   API calls: {result['calls']}")
for event in result["disturbances"]:
    print(f"disturbance: {event}")
if result["error"]:
    print(f"error: {result['error']}")
if result["missing"]:
    print(f"missing: {result['missing']}")
if result["broken"]:
    print(f"not allowed at the end: {result['broken']}")
print("PASS" if result["success"] else "FAIL")
