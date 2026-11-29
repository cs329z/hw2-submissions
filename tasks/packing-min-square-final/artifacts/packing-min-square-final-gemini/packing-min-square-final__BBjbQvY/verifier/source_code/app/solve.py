"""Entry point: produce the best verified layout in plan.json."""
import json
from pathlib import Path
from submission.improve import get_improved_layout

def improve_layout(problem, baseline):
    improved = get_improved_layout()
    if improved is not None:
        return improved
    return baseline

def main():
    here = Path(__file__).resolve().parent
    problem = json.loads((here / 'problem.json').read_text())
    baseline = json.loads((here / 'baseline.json').read_text())
    answer = improve_layout(problem, baseline)
    (here / 'plan.json').write_text(json.dumps(answer, indent=2))

if __name__ == '__main__':
    main()
