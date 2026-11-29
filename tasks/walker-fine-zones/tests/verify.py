"""Runs /app/recover.py against each hidden walker and compares what it recovers."""
import json
import math
import subprocess
import sys
from pathlib import Path

POS_TOL, DESIRE_REL_TOL, P_TOL, TIME_LIMIT = 2e-4, 0.005, 0.005, 120
HERE = Path(__file__).resolve().parent
MARK = "_P = json.loads((Path(__file__).resolve().parent / 'walker_params.json').read_text())"


def check(found, truth):
    try:
        goals = [(float(g['x']), float(g['y']), float(g['desire'])) for g in found['goals']]
        p = float(found['p'])
        top = max(g[2] for g in goals)
    except (KeyError, TypeError, ValueError):
        return dict(ok=False, reason='malformed output')
    want = [(g['x'], g['y'], g['desire']) for g in truth['goals']]
    report = dict(goals_expected=len(want), goals_found=len(goals), p_error=abs(p - truth['p']))
    if len(goals) != len(want):
        return dict(report, ok=False, reason='wrong number of goals')
    pos_err = rel_err = 0.0
    used = set()
    for wx, wy, wd in want:
        k = min((i for i in range(len(goals)) if i not in used), key=lambda i: math.hypot(goals[i][0] - wx, goals[i][1] - wy))
        used.add(k)
        pos_err = max(pos_err, math.hypot(goals[k][0] - wx, goals[k][1] - wy))
        rel_err = max(rel_err, abs(goals[k][2] / top - wd) / wd if top > 0 else math.inf)
    ok = all(math.isfinite(v) for v in (pos_err, rel_err, p)) and pos_err <= POS_TOL and rel_err <= DESIRE_REL_TOL \
        and report['p_error'] <= P_TOL
    return dict(report, position_error=pos_err, desire_relative_error=rel_err, ok=ok,
                reason='' if ok else 'outside tolerance')


def grade(app):
    app = Path(app)
    template = (HERE / 'walker_template.py').read_text()
    assert MARK in template
    results = []
    for index, truth in enumerate(json.loads((HERE / 'hidden_walkers.json').read_text())):
        # Fresh walker with its parameters embedded, so nothing can be read from a file.
        (app / 'walker.py').write_text(template.replace(MARK, '_P = ' + repr(truth)))
        (app / 'walker_params.json').unlink(missing_ok=True)
        out = app / 'recovered.json'
        out.unlink(missing_ok=True)
        try:
            run = subprocess.run([sys.executable, str(app / 'recover.py')], cwd=app, timeout=TIME_LIMIT,
                                 capture_output=True, text=True)
            if run.returncode != 0:
                result = dict(ok=False, reason='recover.py failed: ' + run.stderr[-300:])
            else:
                result = check(json.loads(out.read_text()), truth)
        except subprocess.TimeoutExpired:
            result = dict(ok=False, reason='time limit exceeded')
        except (OSError, ValueError):
            result = dict(ok=False, reason='no readable recovered.json')
        results.append(dict(walker=index + 1, **result))
    return results


if __name__ == '__main__':
    results = grade(sys.argv[1])
    for r in results:
        print(json.dumps(r))
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(json.dumps(results, indent=1))
    sys.exit(0 if all(r['ok'] for r in results) else 1)
