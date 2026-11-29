"""Import student submissions -- always in a separate process.

A submission is a directory containing solution.py, which must define
shortest_path(graph, source, target), plus optional helper modules that
solution.py imports (e.g. `import helpers`).

Student code never runs inside the grader's own process: every import and
every call happens in a freshly forked child (see runner.py). A child starts
from the grader's clean state, so modules, globals, and helper-module names
can never leak between students or between tests, and a child that hangs,
crashes, or exits only affects its own test.
"""

import multiprocessing
import os
import sys
from dataclasses import dataclass
from pathlib import Path

ENTRY_POINT = "shortest_path"
IMPORT_TIMEOUT_SEC = 10

_FORK = multiprocessing.get_context("fork")


class SubmissionError(Exception):
    """Raised when a submission cannot be loaded."""


@dataclass(frozen=True)
class Submission:
    directory: Path


def import_entry_point(directory: Path):
    """Import solution.py from `directory`. Only ever called in a child process."""
    sys.path.insert(0, str(directory))
    module = __import__("solution")
    func = getattr(module, ENTRY_POINT, None)
    if not callable(func):
        raise SubmissionError(f"solution.py does not define {ENTRY_POINT}()")
    return func


def _silence_output() -> None:
    devnull = os.open(os.devnull, os.O_WRONLY)
    os.dup2(devnull, 1)
    os.dup2(devnull, 2)


def _check_import(directory: Path, conn) -> None:
    _silence_output()
    try:
        import_entry_point(directory)
    except BaseException as exc:  # syntax errors, import-time crashes, SystemExit, ...
        conn.send(f"cannot import solution.py ({exc!r})")
    else:
        conn.send(None)


def load_submission(submission_dir) -> Submission:
    """Check (in a child process) that the submission imports and defines the entry point."""
    directory = Path(submission_dir).resolve()
    if not (directory / "solution.py").is_file():
        raise SubmissionError(f"{submission_dir}: missing solution.py")

    receiver, sender = _FORK.Pipe(duplex=False)
    child = _FORK.Process(target=_check_import, args=(directory, sender), daemon=True)
    child.start()
    sender.close()
    try:
        if not receiver.poll(IMPORT_TIMEOUT_SEC):
            raise SubmissionError(f"{submission_dir}: importing solution.py timed out")
        try:
            problem = receiver.recv()
        except EOFError:
            raise SubmissionError(f"{submission_dir}: process exited while importing solution.py")
        if problem:
            raise SubmissionError(f"{submission_dir}: {problem}")
    finally:
        if child.is_alive():
            child.kill()
        child.join()
        receiver.close()
    return Submission(directory)
