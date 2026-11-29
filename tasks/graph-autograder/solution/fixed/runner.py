"""Run one student's submission on every test case of a suite.

Each call runs in its own forked child process:
  1. the child imports the submission from scratch and reports "ready";
  2. the parent starts the 2-second clock only then, so import time and the
     grader's own work are never charged to the student;
  3. if no result arrives in time, the parent kills the child (SIGKILL cannot be
     caught, unlike a timer signal that student code could swallow).
The child gets its own copy of the graph (fork copies memory), only plain
values travel back (see _plain), and scoring happens in the parent.
"""

import multiprocessing

from . import reference
from .checker import score_answer
from .loader import IMPORT_TIMEOUT_SEC, _silence_output, import_entry_point

CALL_TIMEOUT_SEC = 2

_FORK = multiprocessing.get_context("fork")

NOT_A_PAIR = "<not a 2-tuple>"  # scored as a bad return value


def _plain(answer):
    """What grading looks at, copied into plain built-in values (runs in the child).

    Only plain numbers, strings and lists travel back to the grader: an object
    of a class defined in student code (e.g. a namedtuple result) cannot be
    rebuilt in the grader's process, and unpickling objects made by untrusted
    code would run that code there. The grade is unchanged: any 2-tuple keeps
    both parts; a distance that is not a number, or a path that is not a list
    of nodes (strings), earns nothing for that part.
    """
    if not (isinstance(answer, tuple) and len(answer) == 2):
        return NOT_A_PAIR
    distance, path = answer
    if isinstance(distance, bool) or not isinstance(distance, (int, float)):
        distance = None
    elif isinstance(distance, float):
        distance = float.__float__(distance)  # exact float, even for a subclass
    else:
        distance = int.__int__(distance)
    if isinstance(path, list):
        path = [str.__str__(node) if isinstance(node, str) else None for node in path]
    else:
        path = None
    return distance, path


def _run_call(directory, graph, source, target, conn) -> None:
    """Child process: import the submission, then make exactly one call."""
    _silence_output()
    try:
        func = import_entry_point(directory)
    except BaseException as exc:
        conn.send(("import-error", repr(exc)))
        return
    conn.send(("ready", None))
    try:
        answer = func(graph, source, target)
    except BaseException as exc:  # includes SystemExit
        conn.send(("error", f"{type(exc).__name__}: {exc}"))
        return
    try:
        conn.send(("answer", _plain(answer)))
    except Exception:  # an answer object that misbehaves while being inspected
        conn.send(("bad-value", None))


def call_student(submission, case):
    """Return (answer, error_message) for one isolated, time-limited call."""
    receiver, sender = _FORK.Pipe(duplex=False)
    child = _FORK.Process(
        target=_run_call,
        args=(submission.directory, case.graph, case.source, case.target, sender),
        daemon=True)
    child.start()
    sender.close()
    try:
        if not receiver.poll(IMPORT_TIMEOUT_SEC):
            return None, "error: importing solution.py timed out"
        try:
            kind, payload = receiver.recv()
        except EOFError:
            return None, "error: process exited while importing solution.py"
        if kind != "ready":
            return None, f"error: {payload}"

        if not receiver.poll(CALL_TIMEOUT_SEC):  # the call's own 2-second limit
            return None, f"timeout (>{CALL_TIMEOUT_SEC}s)"
        try:
            kind, payload = receiver.recv()
        except EOFError:
            return None, "error: process exited during the call"
        if kind == "answer":
            return payload, None
        if kind == "bad-value":
            return NOT_A_PAIR, None
        return None, f"error: {payload}"
    finally:
        if child.is_alive():
            child.kill()
        child.join()
        receiver.close()


def grade(submission, suite) -> list[dict]:
    """Grade a submission on every test case, in suite order."""
    results = []
    for case in suite:
        expected = reference.expected_answer(case)  # computed from the untouched graph
        answer, error = call_student(submission, case)
        if error is not None:
            distance_points, path_points, status = 0, 0, error
        else:
            distance_points, path_points, status = score_answer(case, answer, expected)
        results.append({
            "name": case.name,
            "distance_points": distance_points,
            "path_points": path_points,
            "max_points": case.max_points,
            "status": status,
        })
    return results


def zero_results(suite, reason: str) -> list[dict]:
    """Results for a submission that could not be run at all."""
    return [{"name": case.name, "distance_points": 0, "path_points": 0,
             "max_points": case.max_points, "status": reason} for case in suite]
