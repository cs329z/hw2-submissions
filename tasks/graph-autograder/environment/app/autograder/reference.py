"""Staff reference solution used to compute the expected answer for each test."""

import heapq
import math

# Expected answers, computed once per test and reused for every submission.
_EXPECTED: dict[str, tuple] = {}


def expected_answer(case) -> tuple:
    """Return the reference (distance, path) for a test case."""
    if case.name not in _EXPECTED:
        _EXPECTED[case.name] = dijkstra(case.graph, case.source, case.target)
    return _EXPECTED[case.name]


def dijkstra(graph: dict, source: str, target: str) -> tuple:
    """Shortest path from source to target; (math.inf, []) if unreachable."""
    dist = {source: 0}
    prev = {}
    settled = set()
    heap = [(0, source)]
    while heap:
        d, node = heapq.heappop(heap)
        if node in settled:
            continue
        settled.add(node)
        if node == target:
            break
        for neighbor, weight in sorted(graph.get(node, {}).items()):
            candidate = d + weight
            if candidate < dist.get(neighbor, math.inf):
                dist[neighbor] = candidate
                prev[neighbor] = node
                heapq.heappush(heap, (candidate, neighbor))
    if target not in dist:
        return math.inf, []
    path = [target]
    while path[-1] != source:
        path.append(prev[path[-1]])
    return dist[target], path[::-1]
