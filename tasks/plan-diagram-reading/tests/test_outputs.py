"""Verifier: every task must be given exactly its direct prerequisites."""

import csv
import json
import os
import sys
from pathlib import Path

ANSWERS = Path(os.environ.get("ANSWERS", "/app/output/prerequisites.csv"))
KEY = Path(os.environ.get("ANSWER_KEY", Path(__file__).parent / "answer_key.json"))


def read_answers(path):
    if not path.is_file():
        print(f"PROBLEM: {path} does not exist")
        return {}
    with open(path, newline="") as f:
        rows = list(csv.reader(f))
    if not rows or [c.strip().lower() for c in rows[0]] != ["task", "prerequisites"]:
        print("PROBLEM: the first line must be the header task,prerequisites")
        return {}
    answers, twice = {}, set()
    for row in rows[1:]:
        if not row:
            continue
        task = row[0].strip().upper()
        if task in answers:
            twice.add(task)
        answers[task] = set(" ".join(row[1:]).upper().replace(",", " ").replace(";", " ").split())
    for task in twice:
        print(f"PROBLEM: {task} appears more than once")
        del answers[task]
    return answers


def main():
    key = {task: set(before) for task, before in json.loads(KEY.read_text()).items()}
    answers = read_answers(ANSWERS)
    correct = found = extra = 0
    total = sum(len(v) for v in key.values())
    print(f"{'task':<6}{'verdict':<10}{'missed arrows from':<28}arrows that are not in the diagram")
    for task, true in key.items():
        given = answers.get(task)
        if given is None:
            print(f"{task:<6}{'missing':<10}{' '.join(sorted(true))}")
            continue
        ok = given == true
        correct += ok
        found += len(given & true)
        extra += len(given - true)
        print(f"{task:<6}{'ok' if ok else 'wrong':<10}{' '.join(sorted(true - given)):<28}{' '.join(sorted(given - true))}")
    print(f"\narrows found: {found} of {total}; arrows reported that do not exist: {extra}")
    print(f"rows correct: {correct} of {len(key)}")
    print("RESULT:", "PASS" if correct == len(key) else "FAIL")
    return 0 if correct == len(key) else 1


if __name__ == "__main__":
    sys.exit(main())
