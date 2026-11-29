"""Compute the expected grades used by verify.py (development tool, not run at verification).

    python3 tasks/graph-autograder/tests/build_expected.py

Grades every submission with a grader written directly from spec/ASSIGNMENT.md,
independent of the autograder's code: each submission runs in its own process,
every call gets a fresh copy of the graph, and paths are checked structurally.
Writes tests/expected.json with
    * per-test (distance_points, path_points) for the official suite and the
      hidden suite, each graded against the hidden submissions, and
    * sha256 hashes of the files the agent must not modify.
"""

import copy
import hashlib
import heapq
import importlib.util
import json
import math
import multiprocessing
mp = multiprocessing.get_context("fork")

from pathlib import Path

TESTS = Path(__file__).resolve().parent
APP = TESTS.parent / "environment" / "app"


def optimal_distance(graph, source, target):
    dist, heap = {source: 0}, [(0, source)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        for v, w in graph[u].items():
            if d + w < dist.get(v, math.inf):
                dist[v] = d + w
                heapq.heappush(heap, (d + w, v))
    return dist.get(target, math.inf)


def grade_one(graph, source, target, answer, optimum, dpts, ppts):
    if not (isinstance(answer, tuple) and len(answer) == 2):
        return 0, 0
    distance, path = answer
    ok_dist = (not isinstance(distance, bool) and isinstance(distance, (int, float))
               and distance == optimum)
    ok_path = False
    if isinstance(path, list):
        if math.isinf(optimum):
            ok_path = path == []
        elif path and path[0] == source and path[-1] == target:
            try:
                ok_path = all(v in graph.get(u, {}) for u, v in zip(path, path[1:])) and \
                    sum(graph[u][v] for u, v in zip(path, path[1:])) == optimum
            except TypeError:
                ok_path = False
    return (dpts if ok_dist else 0), (ppts if ok_path else 0)


def _load(solution_file):
    import sys
    sys.path.insert(0, str(Path(solution_file).parent))  # allow the student's helper modules
    spec = importlib.util.spec_from_file_location("student", solution_file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.shortest_path


def _plain(answer):
    """The parts of an answer that grading looks at, as plain values (made in the
    child, so an answer whose class is defined in student code, e.g. a namedtuple,
    can still be sent back). Non-numbers and non-lists become None (no points)."""
    if not (isinstance(answer, tuple) and len(answer) == 2):
        return None
    distance, path = answer
    if isinstance(distance, bool) or not isinstance(distance, (int, float)):
        distance = None
    else:
        distance = float(distance) if isinstance(distance, float) else int(distance)
    path = [str(n) if isinstance(n, str) else None for n in path] if isinstance(path, list) else None
    return (distance, path)


def _call_child(solution_file, graph, source, target, conn):
    """One call in a fresh process: import, signal readiness, call, send the answer."""
    try:
        func = _load(solution_file)
    except BaseException:
        conn.send(("import-failed", None))
        return
    conn.send(("ready", None))
    try:
        answer = func(graph, source, target)
    except BaseException:
        conn.send(("raised", None))
        return
    try:
        conn.send(("answer", _plain(answer)))
    except BaseException:
        conn.send(("raised", None))


def answer_for(solution_file, graph, source, target):
    """The student's answer, or None if the import fails, it raises, crashes, or runs > 2 s."""
    receiver, sender = mp.Pipe(duplex=False)
    proc = mp.Process(target=_call_child,
                      args=(solution_file, copy.deepcopy(graph), source, target, sender))
    proc.start()
    sender.close()
    try:
        if not receiver.poll(10):
            return None
        kind, _ = receiver.recv()
        if kind != "ready" or not receiver.poll(2):  # the call's own 2-second limit
            return None
        kind, answer = receiver.recv()
        return answer if kind == "answer" else None
    except EOFError:
        return None
    finally:
        if proc.is_alive():
            proc.kill()  # SIGKILL: cannot be swallowed by the student's code
        proc.join()


def grade_all(suite_file: Path, submissions_dir: Path) -> dict:
    suite = json.loads(suite_file.read_text())
    grades = {}
    for sub in sorted(p for p in submissions_dir.iterdir() if p.is_dir()):
        out = {}
        for t in suite["tests"]:
            graph = suite["graphs"][t["graph"]]
            optimum = optimal_distance(graph, t["source"], t["target"])
            answer = answer_for(str(sub / "solution.py"), graph, t["source"], t["target"])
            out[t["name"]] = list(grade_one(graph, t["source"], t["target"], answer, optimum,
                                            t["distance_points"], t["path_points"]))
        grades[sub.name] = out
    return grades


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    official = grade_all(APP / "suite" / "official.json", TESTS / "hidden_submissions")
    hidden = grade_all(TESTS / "hidden_suite.json", TESTS / "hidden_submissions")
    protected = ["suite/official.json", "spec/ASSIGNMENT.md"]
    expected = {
        "official": official,
        "hidden": hidden,
        "protected_sha256": {rel: sha256(APP / rel) for rel in protected},
    }
    (TESTS / "expected.json").write_text(json.dumps(expected, indent=2) + "\n")
    for group, grades in (("official", official), ("hidden", hidden)):
        print(f"{group}:")
        for student, tests in grades.items():
            print(f"  {student:<22} {sum(sum(v) for v in tests.values()):>3}")


if __name__ == "__main__":
    main()
