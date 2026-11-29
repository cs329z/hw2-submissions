"""Generate a layout with the successful agent's preserved search scripts."""
import json
from pathlib import Path
import shutil
import subprocess
import sys


def main():
    app = Path(__file__).resolve().parent
    scripts = app / 'submission'
    candidate = Path('/tmp/candidate_full.json')
    # A stale candidate must never substitute for a successful fresh search.
    candidate.unlink(missing_ok=True)
    shutil.copyfile(scripts / 'nfp_pack_solver.py', '/tmp/nfp_pack_solver.py')
    for name in ['precompute_nfps.py', 'search_nfp_orders.py']:
        subprocess.run([sys.executable, str(scripts / name)], check=True, timeout=300)
    if not candidate.is_file():
        raise RuntimeError('Search did not produce a valid candidate')
    sys.path.insert(0, str(app))
    from variant_check import score
    problem = json.loads((app / 'problem.json').read_text())
    answer = json.loads(candidate.read_text())
    metrics = score(problem, answer)
    if not metrics.get('full_credit'):
        raise RuntimeError(f'Search missed the full-credit target: {metrics}')
    (app / 'plan.json').write_text(json.dumps(answer, indent=2) + '\n')
    (app / 'oracle-metrics.json').write_text(json.dumps(metrics, indent=2) + '\n')
    print(json.dumps(metrics, indent=2))


if __name__ == '__main__':
    main()
