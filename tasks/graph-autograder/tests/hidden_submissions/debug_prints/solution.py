import heapq
import math
import sys


def shortest_path(graph, source, target):
    print(f"shortest_path({source!r}, {target!r})")
    dist = {source: 0}
    prev = {}
    heap = [(0, source)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        print("visit", u, d)
        for v, w in graph[u].items():
            if d + w < dist.get(v, math.inf):
                dist[v] = d + w
                prev[v] = u
                heapq.heappush(heap, (d + w, v))
    if target not in dist:
        print("unreachable", file=sys.stderr)
        return math.inf, []
    path = [target]
    while path[-1] != source:
        path.append(prev[path[-1]])
    return dist[target], path[::-1]


# quick check
example = {"A": {"B": 2, "C": 2}, "B": {"D": 2}, "C": {"D": 2}, "D": {}}
print(shortest_path(example, "A", "D"))
