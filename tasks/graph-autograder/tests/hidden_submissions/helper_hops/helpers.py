# named "dijkstra" but really a breadth-first search (fewest edges)
import math
from collections import deque


def dijkstra(graph, source, target):
    prev, q = {source: None}, deque([source])
    while q:
        u = q.popleft()
        for v in graph[u]:
            if v not in prev:
                prev[v] = u
                q.append(v)
    if target not in prev:
        return math.inf, []
    path, node = [], target
    while node is not None:
        path.append(node)
        node = prev[node]
    path.reverse()
    return sum(graph[a][b] for a, b in zip(path, path[1:])), path
