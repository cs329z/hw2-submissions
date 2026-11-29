"""Replay candidate routes in the trusted, private copy of the engine.

Isolation: only the bytes of /app/solver.py are collected. For every level the
solver is copied into a fresh directory next to a pristine copy of the public
``courier`` module, so edits the agent made to /app/courier.py (or any other
file in /app) cannot influence planning. When the verifier runs as root, the
candidate runs as the unprivileged ``nobody`` user and any process it leaves
behind is killed before the next level and before the reward is written.
"""
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
from typing import Any
from courier import Courier

ROOT = Path(__file__).parent
TIME_LIMIT_SEC = 10
NOBODY = 65534
SANDBOX = hasattr(os, 'geteuid') and os.geteuid() == 0


def kill_candidate_processes():
    """Kill every process owned by the sandbox user (catches detached children)."""
    if not SANDBOX:
        return
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit():
            continue
        try:
            if proc.stat().st_uid == NOBODY:
                os.kill(int(proc.name), signal.SIGKILL)
        except (OSError, ProcessLookupError):
            pass


def run_candidate(source, level):
    """Run plan(level) from `source` in an isolated process; return its stdout."""
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work/'solver.py').write_bytes(source)
        shutil.copy(ROOT/'courier.py', work/'courier.py')
        shutil.copy(ROOT/'worker.py', work/'worker.py')
        for path in (work, *work.iterdir()):
            path.chmod(0o755 if path.is_dir() else 0o644)
        options: dict[str, Any] = (
            {'user': NOBODY, 'group': NOBODY, 'extra_groups': []} if SANDBOX else {})
        try:
            completed = subprocess.run(
                [sys.executable, '-I', str(work/'worker.py'), str(work/'solver.py')],
                input=json.dumps(level), text=True, capture_output=True, cwd=work,
                timeout=TIME_LIMIT_SEC, start_new_session=True,
                env={'PATH': os.environ.get('PATH', ''), 'PYTHONHASHSEED': '0',
                     'HOME': str(work), 'PYTHONDONTWRITEBYTECODE': '1'},
                **options)
        except subprocess.TimeoutExpired:
            raise ValueError(f'Solver exceeded the {TIME_LIMIT_SEC}-second limit')
        finally:
            kill_candidate_processes()
    if completed.returncode:
        raise ValueError('Solver process failed: '+completed.stderr[-600:])
    return completed.stdout


def replay(level, route):
    if not isinstance(route, list) or len(route) > level['max_actions']:
        raise ValueError('Expected a list within the action budget')
    if any(not isinstance(a, str) or a not in ('U', 'D', 'L', 'R') for a in route):
        raise ValueError('Invalid action')
    game = Courier(level)
    observation = game.start()
    for action in route:
        observation = game.move(action)
        if observation.state.name in ('WIN', 'GAME_OVER'):
            break
    return observation.state.name, game.steps_taken, list(game.logical)


def evaluate(solver, levels):
    try:
        source = Path(solver).read_bytes()
    except OSError as error:
        return [{'level': i, 'passed': False, 'error': f'Cannot read solver: {error}'}
                for i in range(len(levels))]
    results = []
    for i, level in enumerate(levels):
        try:
            route = json.loads(run_candidate(source, level))
            state, steps, final = replay(level, route)
            results.append({'level': i, 'passed': state == 'WIN', 'actions': steps,
                            'route_length': len(route), 'state': state, 'final_state': final,
                            'checkpoints': f"{final[3]}/{len(level['checkpoints'])}"})
        except Exception as error:
            results.append({'level': i, 'passed': False, 'error': str(error)})
    return results


if __name__ == '__main__':
    results = evaluate(Path('/app/solver.py'), json.loads((ROOT/'levels.json').read_text()))
    kill_candidate_processes()
    success = bool(results) and all(r['passed'] for r in results)
    out = Path('/logs/verifier')
    out.mkdir(parents=True, exist_ok=True)
    (out/'details.json').write_text(json.dumps(results, indent=2))
    (out/'reward.txt').write_text('1\n' if success else '0\n')
    print(json.dumps({'passed': sum(r['passed'] for r in results), 'total': len(results),
                      'reward': int(success)}))
