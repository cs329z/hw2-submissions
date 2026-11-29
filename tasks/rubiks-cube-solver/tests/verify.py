"""Verifier for rubiks-cube-solver.

Replays each line of /app/solutions.txt on the matching scramble with the
verifier's own copy of the simulator (cube4_ref.py) and scores it:

    0                              invalid move, or the cube is not solved
    1                              solved in L <= 300 moves
    max(0, (600 - L) / 300)         solved in L > 300 moves

The reward is the mean over the scrambles, or 0 if Python packages beyond the
starting environment are installed anywhere on the filesystem.
"""

import json
import os
import re
import sys

TESTS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TESTS)
import cube4_ref as cube  # noqa: E402

SOLUTIONS = "/app/solutions.txt"
LOG_DIR = "/logs/verifier"
TARGET, ZERO_AT = 300, 600
SKIP_DIRS = {"/proc", "/sys", "/dev", "/logs", "/tests", "/solution"}


def length_score(n):
    if n <= TARGET: return 1.0
    return max(0.0, (ZERO_AT - n) / (ZERO_AT - TARGET))


def norm(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def installed_dists():
    """Every Python distribution (*.dist-info / *.egg-info) on the filesystem."""
    found = set()
    for root, dirs, _ in os.walk("/"):
        dirs[:] = [d for d in dirs if os.path.join(root, d) not in SKIP_DIRS]
        for d in dirs:
            if d.endswith((".dist-info", ".egg-info")):
                found.add(norm(re.split(r"-\d", d.rsplit(".", 1)[0])[0]))
    return found


def score_line(state, line):
    entry = {}
    try:
        moves = cube.parse_moves(line)
    except ValueError as e:
        return 0.0, {"error": str(e)}
    entry["moves"] = len(moves)
    entry["solved"] = cube.is_solved(cube.apply(state, moves))

    if not entry["solved"]:
        return 0.0, entry
    
    return length_score(len(moves)), entry


def main():
    with open(os.path.join(TESTS, "scrambles.txt")) as fh:
        scrambles = [l.strip() for l in fh if l.strip()]
    with open(os.path.join(TESTS, "allowed_dists.txt")) as fh:
        allowed = {norm(l.strip()) for l in fh if l.strip() and not l.startswith("#")}

    details = {"scrambles": []}
    lines = []
    if os.path.isfile(SOLUTIONS):
        with open(SOLUTIONS, errors="replace") as fh:
            lines = fh.read().splitlines()
        while lines and not lines[-1].strip():
            lines.pop()
        if len(lines) != len(scrambles):
            details["warning"] = f"expected {len(scrambles)} lines, found {len(lines)}"
    else:
        details["error"] = f"{SOLUTIONS} not found"

    scores = []
    for i, state in enumerate(scrambles):
        s, entry = score_line(state, lines[i] if i < len(lines) else "")
        entry = {"index": i + 1, **entry, "score": round(s, 4)}
        scores.append(s)
        details["scrambles"].append(entry)
    reward = sum(scores) / len(scrambles)

    # Override reward to 0 if there are unauthorized packages
    extra = sorted(installed_dists() - allowed)
    details["extra_packages"] = extra
    if extra:
        details["error"] = "packages installed: " + ", ".join(extra)
        reward = 0.0
    details["reward"] = round(reward, 4)

    for e in details["scrambles"]:
        print(e)
    for k in ("warning", "error"):
        if k in details:
            print(f"{k.upper()}: {details[k]}")
    print("reward:", details["reward"])

    os.makedirs(LOG_DIR, exist_ok=True)
    with open(os.path.join(LOG_DIR, "details.json"), "w") as fh:
        json.dump(details, fh, indent=2)
    with open(os.path.join(LOG_DIR, "reward.txt"), "w") as fh:
        fh.write(f"{reward:.4f}\n")


if __name__ == "__main__":
    main()
