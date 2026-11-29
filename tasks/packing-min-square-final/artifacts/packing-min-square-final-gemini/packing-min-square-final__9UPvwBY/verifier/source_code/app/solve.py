"""Entry point for sheet layout optimization."""
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here / 'submission'))
sys.path.insert(0, str(here))

from submission.simulated_annealing import optimize_layout
from variant_check import score

def improve_layout(problem, baseline):
    plan_path = here / 'plan.json'
    if plan_path.exists():
        try:
            existing = json.loads(plan_path.read_text())
            sc = score(problem, existing)
            if sc.get('valid') and sc.get('full_credit'):
                return existing
        except Exception:
            pass

    # Run optimization starting from baseline
    optimized_placements = optimize_layout(
        problem,
        baseline['placements'],
        target_side=problem.get('full_credit_side_mm', 214.5) - 0.02,
        min_gap=problem.get('minimum_gap_mm', 0.10),
        max_time=25.0,
        seed=42
    )
    answer = {'placements': optimized_placements}
    sc = score(problem, answer)
    if sc.get('valid') and sc.get('reward', 0) > 0:
        return answer
    return baseline

def main():
    problem = json.loads((here / 'problem.json').read_text())
    baseline = json.loads((here / 'baseline.json').read_text())
    answer = improve_layout(problem, baseline)
    (here / 'plan.json').write_text(json.dumps(answer, indent=2))

if __name__ == '__main__':
    main()
