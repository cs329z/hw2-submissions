"""Design checks for the verifier (dev only):  python dev/check_task.py

Feeds the verifier answer sheets that should pass (the right arrows written in
different ways) and sheets that should fail (nothing done, and realistic ways of
misreading the diagram), and checks that each one gets the expected verdict.
"""

import contextlib
import io
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEY = json.loads((ROOT / "tests" / "answer_key.json").read_text())
ARROWS = {(a, b) for b, before in KEY.items() for a in before}


def sheet(arrows, header="task,prerequisites", sep=" ", tasks=None, case=str):
    rows = [header]
    for task in (tasks if tasks is not None else sorted(KEY)):
        rows.append(f"{case(task)},{sep.join(case(a) for a, b in sorted(arrows) if b == task)}")
    return "\n".join(rows) + "\n"


def all_ancestors():
    out = set(ARROWS)
    changed = True
    while changed:
        changed = False
        for a, b in list(out):
            for c, d in ARROWS:
                if d == a and (c, b) not in out:
                    out.add((c, b))
                    changed = True
    return out


some = sorted(ARROWS)
codes = sorted(KEY)
not_there = next((a, b) for a in codes for b in codes if a != b and (a, b) not in ARROWS and (b, a) not in ARROWS)
elsewhere = next(b for b in codes if b != some[20][1] and (some[20][0], b) not in ARROWS and b != some[20][0])
shared = [(a, b) for a, b in some if len(KEY[b]) >= 3][::7][:3]      # arrows whose box also receives other arrows
quoted = "task,prerequisites\n" + "".join(
    f'{t},"{", ".join(a for a, b in sorted(ARROWS, reverse=True) if b == t)}"\n' for t in sorted(KEY, reverse=True))
CASES = [
    # (description, sheet text or None for "no file", should pass)
    ("the right arrows", sheet(ARROWS), True),
    ("same arrows, lower case and capital header", sheet(ARROWS, header="Task,Prerequisites", case=str.lower), True),
    ("same arrows, rows and codes in another order, comma-separated in quotes", quoted, True),
    ("no answer file", None, False),
    ("header only", "task,prerequisites\n", False),
    ("every task listed with no prerequisites", sheet(set()), False),
    ("one arrow missing", sheet(ARROWS - {some[7]}), False),
    ("one arrow that is not in the diagram", sheet(ARROWS | {not_there}), False),
    ("one arrow attached to the wrong box", sheet((ARROWS - {some[20]}) | {(some[20][0], elsewhere)}), False),
    ("all arrows reversed (successors instead of prerequisites)", sheet({(b, a) for a, b in ARROWS}), False),
    ("prerequisites of prerequisites included", sheet(all_ancestors()), False),
    ("three arrows missed at boxes that receive several arrows (the mistake seen in a pilot run)",
     sheet(ARROWS - set(shared)), False),
    ("one task row left out", sheet(ARROWS, tasks=[t for t in sorted(KEY) if t != codes[14]]), False),
    ("every task row written twice", sheet(ARROWS) + sheet(ARROWS, header="").lstrip("\n"), False),
]


def main():
    tmp = Path("/tmp/check_plan_answers.csv")
    failures = 0
    for name, text, should_pass in CASES:
        tmp.unlink(missing_ok=True)
        if text is not None:
            tmp.write_text(text)
        run = subprocess.run([sys.executable, str(ROOT / "tests" / "test_outputs.py")], capture_output=True, text=True,
                             env=dict(os.environ, ANSWERS=str(tmp)))
        passed = run.returncode == 0
        rows = [line for line in run.stdout.splitlines() if line.startswith("rows correct")]
        good = passed == should_pass
        failures += not good
        print(f"{'as expected' if good else 'UNEXPECTED':<12}{'PASS' if passed else 'FAIL':<6}{rows[0] if rows else '':<26}{name}")
    print("\nall checks as expected" if not failures else f"\n{failures} check(s) NOT as expected")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
