"""Grade /app/answers.json against the official CS312 Optimization 2 quiz key.

Reward = points earned / 130, following the official answer sheet: each row is worth its quiz
points, and in the rows the key marks as ordered, the adjacent option earns half the row's points.
Rationale text is not graded. A missing or unparsable answers file scores 0.
"""

import json
import sys
from pathlib import Path

ANSWERS = Path("/app/answers.json")
LOG_DIR = Path("/logs/verifier")

# row: (points, correct option, options that earn half credit)
KEY = {
    "q1a_i": (4, 2, ()),
    "q1a_ii": (4, 4, ()),
    "q1a_iii": (4, 3, ()),
    "q1b": (8, 2, ()),
    "q2a": (10, 3, ()),
    "q2b": (10, 2, ()),
    "q3a": (10, 1, ()),
    "q3b": (10, 3, (2, 4)),
    "q4a": (10, 2, ()),
    "q4b": (10, 1, (2,)),
    "q5a": (10, 3, (2, 4)),
    "q5b": (10, 3, ()),
    "q6a": (10, 1, (2,)),
    "q6b": (10, 2, ()),
    "q7": (10, 4, (3,)),
}
TOTAL = sum(points for points, _, _ in KEY.values())
assert TOTAL == 130


def parse_choice(value):
    """Accept an int or a numeric string; anything else (incl. bool) is no answer."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None


def grade(answers: dict) -> tuple[float, list[dict]]:
    rows, earned = [], 0.0
    for row, (points, correct, half) in KEY.items():
        choice = parse_choice(answers.get(row))
        score = points if choice == correct else points / 2 if choice in half else 0.0
        earned += score
        rows.append({"row": row, "answer": choice, "correct": correct, "points": score, "max": points})
    return earned / TOTAL, rows


def main() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    try:
        answers = json.loads(ANSWERS.read_text())
        if not isinstance(answers, dict):
            raise ValueError("answers.json must contain a JSON object")
    except Exception as exc:  # missing file, bad JSON, wrong type
        print(f"Could not read {ANSWERS}: {exc}; reward 0")
        answers = {}

    reward, rows = grade(answers)
    for r in rows:
        print(f"{r['row']:8s} answer={r['answer']!s:5s} correct={r['correct']}  {r['points']:4.1f}/{r['max']}")
    print(f"TOTAL {reward * TOTAL:.1f}/{TOTAL} -> reward {reward:.4f}")
    (LOG_DIR / "grading.json").write_text(json.dumps({"reward": reward, "rows": rows}, indent=2))
    (LOG_DIR / "reward.txt").write_text(f"{reward:.4f}\n")


if __name__ == "__main__":
    sys.exit(main())
