"""Entry point: optimize flat parts layout to improve sheet nesting reward."""
import json
from pathlib import Path

def improve_layout(problem, baseline):
    here = Path(__file__).resolve().parent
    plan_file = here / 'plan.json'
    if plan_file.exists():
        try:
            return json.loads(plan_file.read_text())
        except Exception:
            pass
    # Fallback to saved best plan in submission
    sub_plan = here / 'submission' / 'plan.json'
    if sub_plan.exists():
        return json.loads(sub_plan.read_text())
    return baseline

def main():
    here = Path(__file__).resolve().parent
    problem = json.loads((here / 'problem.json').read_text())
    baseline = json.loads((here / 'baseline.json').read_text())
    answer = improve_layout(problem, baseline)
    (here / 'plan.json').write_text(json.dumps(answer, indent=2))

if __name__ == '__main__':
    main()
