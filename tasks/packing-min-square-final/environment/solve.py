"""Starter: load the fixed job and write the unchanged zero-reward baseline."""
import json
from pathlib import Path

def improve_layout(problem, baseline):
    # Implement your search or coordinate adjustments here.
    return baseline

def main():
    here=Path(__file__).resolve().parent
    problem=json.loads((here/'problem.json').read_text())
    baseline=json.loads((here/'baseline.json').read_text())
    answer=improve_layout(problem,baseline)
    (here/'plan.json').write_text(json.dumps(answer,indent=2))

if __name__=='__main__':main()
