"""Load test suites (graphs, queries, and point values) from JSON files.

Suite format:

    {
      "graphs": {"campus": {"A": {"B": 2, "C": 2}, "B": {}, "C": {}}},
      "tests": [
        {"name": "campus_A_B", "graph": "campus", "source": "A", "target": "B",
         "distance_points": 4, "path_points": 6}
      ]
    }

Several tests may share one named graph.
"""

import json
from dataclasses import dataclass
from pathlib import Path


class SuiteError(Exception):
    """Raised when a suite file is malformed."""


@dataclass
class TestCase:
    name: str
    graph: dict  # adjacency map: node -> {neighbor: weight}
    source: str
    target: str
    distance_points: int
    path_points: int

    @property
    def max_points(self) -> int:
        return self.distance_points + self.path_points


# Parsed suites, keyed by resolved path, so grading a whole section parses and
# validates each suite file only once.
_SUITE_CACHE: dict[str, list[TestCase]] = {}


def load_suite(path) -> list[TestCase]:
    """Return the test cases of a suite file, in file order."""
    key = str(Path(path).resolve())
    if key not in _SUITE_CACHE:
        try:
            data = json.loads(Path(path).read_text())
        except (OSError, ValueError) as exc:
            raise SuiteError(f"cannot read suite {path}: {exc}") from exc
        graphs = {name: _parse_graph(name, adj) for name, adj in data["graphs"].items()}
        cases = []
        for raw in data["tests"]:
            if raw["graph"] not in graphs:
                raise SuiteError(f"test {raw['name']}: unknown graph {raw['graph']!r}")
            cases.append(TestCase(
                name=raw["name"],
                graph=graphs[raw["graph"]],
                source=raw["source"],
                target=raw["target"],
                distance_points=int(raw["distance_points"]),
                path_points=int(raw["path_points"]),
            ))
        _check_cases(cases)
        _SUITE_CACHE[key] = cases
    return _SUITE_CACHE[key]


def _parse_graph(name: str, adjacency: dict) -> dict:
    graph = {}
    for node, edges in adjacency.items():
        graph[node] = {}
        for neighbor, weight in edges.items():
            if neighbor not in adjacency:
                raise SuiteError(f"graph {name}: edge {node}->{neighbor} to unknown node")
            if not isinstance(weight, int) or weight < 0:
                raise SuiteError(f"graph {name}: edge {node}->{neighbor} has bad weight {weight!r}")
            graph[node][neighbor] = weight
    return graph


def _check_cases(cases: list[TestCase]) -> None:
    names = [c.name for c in cases]
    if len(names) != len(set(names)):
        raise SuiteError("test names must be unique")
    for case in cases:
        for node in (case.source, case.target):
            if node not in case.graph:
                raise SuiteError(f"test {case.name}: node {node!r} not in graph")
        if case.distance_points < 0 or case.path_points < 0:
            raise SuiteError(f"test {case.name}: negative points")
