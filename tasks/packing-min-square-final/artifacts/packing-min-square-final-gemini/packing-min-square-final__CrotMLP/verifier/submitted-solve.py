"""Entry point: optimize sheet layout and write /app/plan.json."""
import json
from pathlib import Path
from variant_check import score
from submission.optimizer import optimize_layout

def improve_layout(problem, baseline):
    here = Path(__file__).resolve().parent
    plan_path = here / 'plan.json'
    
    # If a valid, improved plan already exists, use it as starting point
    best_plan = baseline
    best_score = score(problem, baseline)
    
    if plan_path.exists():
        try:
            saved_plan = json.loads(plan_path.read_text())
            s = score(problem, saved_plan)
            if s['valid'] and s['reward'] > best_score['reward']:
                best_plan = saved_plan
                best_score = s
        except Exception:
            pass
            
    # Run optimizer for a short duration
    try:
        candidate = optimize_layout(problem, best_plan, timeout_sec=2.0)
        cand_score = score(problem, candidate)
        if cand_score['valid'] and cand_score['reward'] >= best_score['reward']:
            return candidate
    except Exception:
        pass

    return best_plan

def main():
    here = Path(__file__).resolve().parent
    problem = json.loads((here / 'problem.json').read_text())
    baseline = json.loads((here / 'baseline.json').read_text())
    answer = improve_layout(problem, baseline)
    (here / 'plan.json').write_text(json.dumps(answer, indent=2))

if __name__ == '__main__':
    main()
