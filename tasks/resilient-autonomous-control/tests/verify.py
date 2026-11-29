"""Behavioural verifier for the resilient autonomous control task.

Runs /app/policy.py on every hidden episode in episodes.json, with the drive and
camera faults applied, and counts the episodes in which the environment itself reports success. The verifier owns the
environment; the policy runs in a separate process as the unprivileged user
"nobody" and is sent observations only.

Exit status 0 means at most ALLOWED_FAILURES episodes were not solved. test.sh turns that into the
reward. Per-level results are printed and saved as JSON for later analysis.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python -I does not add the script's directory

TIME_BUDGET_SEC = 600.0       # stop starting new episodes after this long
MAX_FAILURES_PER_LEVEL = 3    # more than ALLOWED_FAILURES: the task is already failed
# A lost forward command cannot always be told apart from one that worked (in a long
# uniform corridor the view is the same). The reference controller fails about 1 episode
# in 5,000 for this reason (2 of 10,500 held-out episodes), so a small number of failed
# episodes is allowed: two is the smallest allowance at which a controller as reliable as
# the reference passes at least 99.9% of the time.
ALLOWED_FAILURES = 2


def changed_library_files() -> list[str]:
    """Return the MiniGrid and Gymnasium source files that differ from the pinned release.

    The verifier runs in the container the agent worked in, so it checks that
    the simulator it is about to trust has not been edited.
    """
    import gymnasium
    import minigrid

    expected = json.loads((HERE / "package_hashes.json").read_text())
    roots = {"gymnasium": Path(gymnasium.__file__).parent, "minigrid": Path(minigrid.__file__).parent}
    changed = []
    for name, digest in expected.items():
        package, _, relative = name.partition("/")
        path = roots[package] / relative
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            changed.append(name)
    return changed


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify the resilient autonomous control policy.")
    parser.add_argument("--policy", default="/app/policy.py", help="the policy file to evaluate")
    parser.add_argument("--details", default="/logs/verifier/details.json",
                        help="where to save per-level results")
    arguments = parser.parse_args()

    changed = changed_library_files()
    if changed:
        print(f"FAIL  simulator files were modified: {changed[:5]}")
        Path(arguments.details).write_text(json.dumps({"error": "simulator modified", "files": changed}) + "\n")
        return 1

    from episode_runner import run_episode  # imported only after the check above

    # Work on copies that "nobody" can read: the policy host (nothing secret in
    # it) and the folder holding the policy, whatever its file permissions are.
    work_dir = Path(tempfile.mkdtemp(prefix="agent_verify_"))
    host_path = work_dir / "policy_host.py"
    shutil.copy(HERE / "policy_host.py", host_path)
    policy_source = Path(arguments.policy).resolve()
    shutil.copytree(policy_source.parent, work_dir / "policy", symlinks=True)
    policy_path = work_dir / "policy" / policy_source.name
    for folder, _, files in os.walk(work_dir):
        os.chmod(folder, 0o755)
        for name in files:
            if not os.path.islink(os.path.join(folder, name)):
                os.chmod(os.path.join(folder, name), 0o644)
    as_user = "nobody" if os.geteuid() == 0 else None

    episodes = json.loads((HERE / "episodes.json").read_text())
    started = time.monotonic()
    results = {}
    for level, seeds in episodes.items():
        solved, failures = 0, []
        for seed in seeds:
            if len(failures) >= MAX_FAILURES_PER_LEVEL:
                failures.append({"seed": seed, "steps": 0, "reason": "not run: level already failed"})
                continue
            if time.monotonic() - started > TIME_BUDGET_SEC:
                failures.append({"seed": seed, "steps": 0, "reason": "not run: verifier time budget used up"})
                continue
            succeeded, steps, reason = run_episode(str(policy_path), str(host_path), level, seed,
                                                   as_user=as_user)
            if succeeded:
                solved += 1
            else:
                failures.append({"seed": seed, "steps": steps, "reason": reason})
        results[level] = {"solved": solved, "episodes": len(seeds), "passed": solved == len(seeds),
                          "failures": failures}
        first = f"  (first failure: seed {failures[0]['seed']}, {failures[0]['reason']})" if failures else ""
        print(f"{'PASS' if solved == len(seeds) else 'FAIL'}  {level}  {solved}/{len(seeds)}{first}")

    total_solved = sum(result["solved"] for result in results.values())
    total = sum(result["episodes"] for result in results.values())
    print(f"{total_solved} of {total} episodes solved; "
          f"{sum(result['passed'] for result in results.values())} of {len(results)} levels passed")
    try:
        Path(arguments.details).write_text(json.dumps(results, indent=2) + "\n")
    except OSError as error:
        print(f"could not save details: {error}")
    print(f"{total - total_solved} episode(s) not solved; {ALLOWED_FAILURES} allowed")
    return 0 if total - total_solved <= ALLOWED_FAILURES else 1


if __name__ == "__main__":
    sys.exit(main())
