"""Measure how much each labelled update ("trap") matters at a given budget.

For each trap, build the facts an agent would believe if it missed that one update, enumerate
the itineraries that look valid under those facts (cheapest first), and report the share the real
verifier rejects. A trap is on the critical path when that share is high, or when missing the update
leaves no valid plan at all (the agent then has to break a rule).

    python3 tasks/rednote-trip-planner/dev/analyze_traps.py [--budget N] [--limit N]
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "tests"))
sys.path.insert(0, str(TASK / "dev"))
import generate_data as G  # noqa: E402
from check_itinerary import check  # noqa: E402
from solve import itineraries, to_json  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", type=int, default=None)
    ap.add_argument("--limit", type=int, default=3000)
    args = ap.parse_args()
    notes = json.loads((TASK / "tests" / "ground_truth.json").read_text())["notes"]
    truth = G.build_truth(notes, budget=args.budget)
    budget = truth["request"]["budget"]
    places = truth["places"]

    true_plans = list(itineraries(truth, limit=args.limit))
    meal_sets = Counter(frozenset(p for d in plans for p, c, *_ in d if c == "restaurant") for _, plans in true_plans)
    print(f"budget {budget}: {len(true_plans)}{'+' if len(true_plans) >= args.limit else ''} valid itineraries, "
          f"{len(meal_sets)} distinct restaurant sets among them")
    for ms, n in meal_sets.most_common(5):
        print(f"   {n:5d} x {sorted(places[p]['name'] for p in ms)}")

    print(f"\n{'trap (update the agent missed)':34s} {'looks-valid plans':>18s} {'rejected':>9s}")
    for trap in truth["traps"]:
        stale = G.build_truth(notes, skip_trap=trap, budget=budget)
        plans = list(itineraries(stale, limit=args.limit))
        if not plans:
            print(f"{trap:34s} {'0 (no plan at all)':>18s} {'-':>9s}")
            continue
        bad = sum(bool(check(to_json(truth, p), truth)) for _, p in plans)
        print(f"{trap:34s} {len(plans):>17d}{'+' if len(plans) >= args.limit else ' '} {bad / len(plans):>8.0%}")


if __name__ == "__main__":
    main()
