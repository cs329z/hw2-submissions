"""Run one student's function on every test case of a suite."""

import signal
import time

from . import reference
from .checker import score_answer

CALL_TIMEOUT_SEC = 2


class CallTimeout(Exception):
    pass


def _on_alarm(signum, frame):
    raise CallTimeout()


def call_student(func, case, deadline):
    """Call the student's function; return (answer, error_message)."""
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        return None, f"timeout (>{CALL_TIMEOUT_SEC}s)"
    signal.signal(signal.SIGALRM, _on_alarm)
    signal.setitimer(signal.ITIMER_REAL, remaining)
    try:
        answer = func(case.graph, case.source, case.target)
    except CallTimeout:
        return None, f"timeout (>{CALL_TIMEOUT_SEC}s)"
    except Exception as exc:
        return None, f"error: {type(exc).__name__}: {exc}"
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
    return answer, None


def grade(func, suite) -> list[dict]:
    """Grade a student's function on every test case, in suite order."""
    results = []
    deadline = time.monotonic() + CALL_TIMEOUT_SEC
    for case in suite:
        answer, error = call_student(func, case, deadline)
        expected = reference.expected_answer(case)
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
