"""Regenerate the scrambles and the verifier's simulator copy (authoring tool).

    python3 tests/gen_scrambles.py        (run from tasks/rubiks-cube-solver/)

Each scramble is 40 random moves from the 36-move set, never turning the same
face twice in a row (seed 4444). Writes environment/scrambles.txt and
tests/scrambles.txt, and copies environment/cube4.py to tests/cube4_ref.py so
grading never depends on the agent-visible copy.
"""

import os
import random
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "environment"))
import cube4  # noqa: E402

SEED, COUNT, LENGTH = 4444, 10, 40


def inverse(m):
    return m[:-1] if m.endswith("'") else (m if m.endswith("2") else m + "'")


rng = random.Random(SEED)
scrambles = []
for _ in range(COUNT):
    seq, prev = [], None
    while len(seq) < LENGTH:
        m = rng.choice(cube4.MOVE_NAMES)
        if m[0] != prev:
            seq.append(m)
            prev = m[0]
    state = cube4.apply(cube4.SOLVED, seq)
    assert not cube4.is_solved(state)
    assert cube4.is_solved(cube4.apply(state, [inverse(m) for m in reversed(seq)]))
    scrambles.append(state)

for path in ("environment/scrambles.txt", "tests/scrambles.txt"):
    with open(os.path.join(ROOT, path), "w") as fh:
        fh.write("\n".join(scrambles) + "\n")
shutil.copyfile(os.path.join(ROOT, "environment/cube4.py"), os.path.join(ROOT, "tests/cube4_ref.py"))
print(f"wrote {COUNT} scrambles")
