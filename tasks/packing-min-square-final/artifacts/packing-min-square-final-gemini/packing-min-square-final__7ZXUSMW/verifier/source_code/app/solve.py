"""Improve sheet layout: arrange twelve parts in an improved square tray."""
import json
import sys
from pathlib import Path

# Add submission directory to path
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here / 'submission'))

from optimize import get_optimized_layout

def improve_layout(problem, baseline):
    return get_optimized_layout()

def main():
    problem = json.loads((here / 'problem.json').read_text())
    baseline = json.loads((here / 'baseline.json').read_text())
    answer = improve_layout(problem, baseline)
    (here / 'plan.json').write_text(json.dumps(answer, indent=2))

if __name__ == '__main__':
    main()
