"""Score a student's answer for one test case (rules: spec/ASSIGNMENT.md, "Grading")."""

import math


def score_answer(case, answer, expected) -> tuple[int, int, str]:
    """Return (distance_points, path_points, status) for one returned value."""
    if not (isinstance(answer, tuple) and len(answer) == 2):
        return 0, 0, "bad return value (expected a (distance, path) tuple)"
    distance, path = answer
    expected_distance, _expected_path = expected

    distance_points = case.distance_points if same_distance(distance, expected_distance) else 0
    path_points = case.path_points if check_path(case, path, expected_distance) else 0

    if distance_points + path_points == case.max_points:
        status = "ok"
    elif distance_points:
        status = "wrong path"
    elif path_points:
        status = "wrong distance"
    else:
        status = "wrong"
    return distance_points, path_points, status


def same_distance(distance, expected_distance) -> bool:
    if isinstance(distance, bool) or not isinstance(distance, (int, float)):
        return False
    return distance == expected_distance


def check_path(case, path, expected_distance) -> bool:
    """A path earns credit if it is *a* shortest path from source to target.

    Any valid shortest path is accepted, not just the reference's choice.
    """
    if not isinstance(path, list):
        return False
    if math.isinf(expected_distance):
        return path == []
    if not path or path[0] != case.source or path[-1] != case.target:
        return False
    weight = path_weight(case.graph, path)
    return weight is not None and weight == expected_distance


def path_weight(graph: dict, path: list):
    """Total weight of a path, or None if it uses an edge that does not exist."""
    total = 0
    try:
        for u, v in zip(path, path[1:]):
            if u not in graph or v not in graph[u]:
                return None
            total += graph[u][v]
    except TypeError:  # unhashable node values
        return None
    return total
