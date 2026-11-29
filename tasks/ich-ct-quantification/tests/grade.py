"""Verifier for the ich-ct-quantification task (Python standard library only).

test.sh runs the agent's /app/ich_report.py once per grading case and saves each
result as <outputs_dir>/<case>.json. This script compares every case with the
expected measurements using the rules stated in instruction.md: numeric fields
within 1% relative tolerance, centroid coordinates within 1 mm each,
largest_slice_index exact, side exact (case-insensitive).

Writes:
  /logs/verifier/reward.txt             1 if every field of every case is correct, else 0
  /logs/verifier/grading_details.json   per-case, per-field comparison
and prints a readable summary to stdout (captured as test-stdout.txt).

Usage:
    python3 grade.py <outputs_dir> [expected_json] [logs_dir]
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

REL_TOL = 0.01  # 1% relative tolerance, stated in instruction.md
COORD_TOL_MM = 1.0  # centroid coordinates: within 1 mm each, stated in instruction.md
EXACT_INT_FIELDS = {"largest_slice_index"}
TEXT_FIELDS = {"side"}
VECTOR_FIELDS = {"centroid_ras_mm"}


def as_number(got) -> float | None:
    """Return got as a finite float, or None if it is not a finite number (or numeric string)."""
    if isinstance(got, bool) or not isinstance(got, (int, float, str)):
        return None
    try:
        value = float(got)
    except (ValueError, OverflowError):
        return None
    return value if math.isfinite(value) else None


def field_matches(field: str, expected, got) -> bool:
    """Return True if one reported field matches the expected value under the task's rules."""
    if field in TEXT_FIELDS:
        return isinstance(got, str) and got.strip().lower() == str(expected).lower()
    if field in VECTOR_FIELDS:
        if not isinstance(got, (list, tuple)) or len(got) != len(expected):
            return False
        values = [as_number(v) for v in got]
        return all(v is not None and abs(v - e) <= COORD_TOL_MM for v, e in zip(values, expected))
    value = as_number(got)
    if value is None:
        return False
    if field in EXACT_INT_FIELDS:
        return value == int(expected)
    return math.isclose(value, float(expected), rel_tol=REL_TOL)


def load_case_output(path: Path) -> tuple[dict | None, str | None]:
    """Return (report dict, None) for one case's output file, or (None, problem description)."""
    if not path.is_file():
        return None, "no output file (the script failed, timed out, or wrote elsewhere)"
    try:
        report = json.loads(path.read_text(encoding="utf-8-sig"))  # tolerate a byte-order mark
    except (ValueError, UnicodeDecodeError) as exc:
        return None, f"output is not valid JSON: {exc}"
    if not isinstance(report, dict):
        return None, "output must be a JSON object of measurements"
    return report, None


def grade(outputs_dir: Path, expected_path: Path) -> dict:
    """Compare every case's output with the expected values and return a details dict with a 0/1 reward."""
    expected = json.loads(expected_path.read_text())
    total = sum(len(fields) for fields in expected.values())
    details: dict = {"reward": 0, "problems": [], "fields_correct": 0, "fields_total": total, "cases": {}}

    for case, exp_fields in expected.items():
        got_case, problem = load_case_output(outputs_dir / f"{case}.json")
        if problem:
            details["problems"].append(f"{case}: {problem}")
            got_case = {}
        case_result = {}
        for field, exp_value in exp_fields.items():
            got = got_case.get(field)
            ok = field in got_case and field_matches(field, exp_value, got)
            case_result[field] = {"expected": exp_value, "got": got, "ok": ok}
            details["fields_correct"] += ok
        details["cases"][case] = case_result

    # A scan's report is correct only if every field is correct (a report with the wrong
    # side or volume is a wrong report), so summarize per scan as well as per field.
    scan_ok = {case: all(c["ok"] for c in fields.values()) for case, fields in details["cases"].items()}
    examples = [c for c in scan_ok if c.startswith("case_")]
    hidden = [c for c in scan_ok if not c.startswith("case_")]
    details["scans"] = {
        "example_correct": sum(scan_ok[c] for c in examples), "example_total": len(examples),
        "hidden_correct": sum(scan_ok[c] for c in hidden), "hidden_total": len(hidden),
        "per_scan": {c: ("correct" if ok else "wrong") for c, ok in scan_ok.items()},
    }
    all_ok = details["fields_correct"] == total and not details["problems"]
    details["reward"] = 1 if all_ok else 0
    return details


def summarize(details: dict) -> str:
    """Return a readable summary led by per-scan results, then any problems and wrong fields."""
    sc = details.get("scans", {})
    lines = [f"reward: {details['reward']}"]
    if sc:
        lines.append(f"example scans correct: {sc['example_correct']}/{sc['example_total']}")
        lines.append(f"hidden registry scans correct: {sc['hidden_correct']}/{sc['hidden_total']}")
    lines += [f"problem: {p}" for p in details["problems"]]
    for case, fields in details["cases"].items():
        wrong = [f for f, cell in fields.items() if not cell["ok"]]
        if not wrong:
            lines.append(f"  {case:18s} correct")
            continue
        if all(cell["got"] is None for cell in fields.values()):
            lines.append(f"  {case:18s} WRONG: no report")
            continue
        lines.append(f"  {case:18s} WRONG: {', '.join(wrong)}")
        for field in wrong:
            cell = fields[field]
            lines.append(f"      {field:22s} expected {cell['expected']!r:>24}   got {cell['got']!r}")
    lines.append(f"fields correct: {details['fields_correct']}/{details['fields_total']}")
    return "\n".join(lines)


def main() -> None:
    """Grade the per-case outputs, print the summary, and write reward.txt and grading_details.json."""
    outputs = Path(sys.argv[1])
    expected = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/tests/expected.json")
    logs = Path(sys.argv[3]) if len(sys.argv) > 3 else Path("/logs/verifier")
    details = grade(outputs, expected)
    print(summarize(details))
    logs.mkdir(parents=True, exist_ok=True)
    (logs / "grading_details.json").write_text(json.dumps(details, indent=2))
    (logs / "reward.txt").write_text(f"{details['reward']}\n")


if __name__ == "__main__":
    main()
