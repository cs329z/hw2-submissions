"""Command line: python -m autograder [--suite SUITE] [--output REPORT] SUBMISSION_DIR..."""

import argparse
import sys
from pathlib import Path

from .loader import SubmissionError, load_submission
from .report import build_report, print_summary, write_report
from .runner import grade, zero_results
from .suite import SuiteError, load_suite

DEFAULT_SUITE = Path(__file__).resolve().parent.parent / "suite" / "official.json"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m autograder",
        description="Grade shortest_path submissions against a test suite.")
    parser.add_argument("submissions", nargs="+", type=Path,
                        help="submission directories, each containing solution.py")
    parser.add_argument("--suite", type=Path, default=DEFAULT_SUITE,
                        help=f"test suite JSON (default: {DEFAULT_SUITE})")
    parser.add_argument("--output", type=Path, help="write the JSON report to this file")
    parser.add_argument("--quiet", action="store_true", help="do not print the summary")
    args = parser.parse_args(argv)

    try:
        suite = load_suite(args.suite)
    except SuiteError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    graded = []
    for submission in args.submissions:
        student = submission.resolve().name
        try:
            func = load_submission(submission)
        except SubmissionError as exc:
            graded.append((student, zero_results(suite, "not graded"), str(exc)))
            continue
        graded.append((student, grade(func, suite), None))

    report = build_report(args.suite, suite, graded)
    if args.output:
        write_report(report, args.output)
    if not args.quiet:
        print_summary(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
