"""Import student submissions.

A submission is a directory containing solution.py, which must define
shortest_path(graph, source, target).
"""

import importlib
import sys
from pathlib import Path

ENTRY_POINT = "shortest_path"


class SubmissionError(Exception):
    """Raised when a submission cannot be loaded."""


def load_submission(submission_dir):
    """Import a student's solution.py and return their shortest_path function."""
    submission_dir = Path(submission_dir)
    if not (submission_dir / "solution.py").is_file():
        raise SubmissionError(f"{submission_dir}: missing solution.py")

    sys.path.insert(0, str(submission_dir))
    try:
        module = importlib.import_module("solution")
    except Exception as exc:  # syntax errors, import-time crashes, ...
        raise SubmissionError(f"{submission_dir}: cannot import solution.py ({exc!r})") from exc
    finally:
        sys.path.remove(str(submission_dir))

    func = getattr(module, ENTRY_POINT, None)
    if not callable(func):
        raise SubmissionError(f"{submission_dir}: solution.py does not define {ENTRY_POINT}()")
    return func
