# Programming Assignment 4: Shortest Paths

Implement Dijkstra's algorithm for directed graphs with nonnegative integer edge weights.

## What to submit

Submit a directory containing `solution.py`, which defines:

```python
def shortest_path(graph, source, target):
    ...
    return distance, path
```

You may split your code across additional `.py` modules in the same directory and import them from `solution.py` at the top of the file (for example, `import helpers`). You may use the Python standard library. Anything you print is ignored.

## Input

- `graph` is a dict that maps every node to a dict of its outgoing edges, `{neighbor: weight}`. Every node appears as a key, even if it has no outgoing edges.
- Nodes are strings. Edges are directed, and weights are nonnegative integers (zero is allowed).
- Graphs have at most 10,000 nodes.
- `source` and `target` are nodes of the graph.
- Each call to `shortest_path` receives its own copy of the graph, so you may modify it.

Example:

```python
graph = {"A": {"B": 2, "C": 2}, "B": {"D": 2}, "C": {"D": 2}, "D": {}}
shortest_path(graph, "A", "D")   # (4, ["A", "B", "D"])  or  (4, ["A", "C", "D"])
```

## Output

Return a tuple `(distance, path)`:

- `distance`: the total weight of a shortest path from `source` to `target`.
- `path`: a list of nodes, starting with `source` and ending with `target`, where each consecutive pair is an edge of the graph and the total weight equals `distance`. If several shortest paths exist, **any one of them** is accepted.
- If `source == target`, return `(0, [source])`.
- If `target` is unreachable from `source`, return `(math.inf, [])`.

## Grading

Each test case calls `shortest_path` once and awards two separate parts:

- **Distance points** if the returned `distance` equals the length of a shortest path (`math.inf` when the target is unreachable).
- **Path points** if the returned `path` is a list that is a valid shortest path: it starts at `source`, ends at `target`, every consecutive pair is an edge of the graph, and its total weight equals the length of a shortest path. When the target is unreachable, the path must be the empty list.

The two parts are independent: a correct path still earns path points when the distance is wrong, and vice versa. Each call has its own time limit of 2 seconds. If a call does not return a 2-tuple, raises an exception, or runs longer than 2 seconds, that test earns 0 points; a call that runs longer than 2 seconds is stopped. A submission that cannot be imported (for example, because of a syntax error) earns 0 points on every test. Your score is the sum over all test cases. It depends only on your own submission.
