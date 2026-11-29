import heapq
import math
from collections import namedtuple

Result = namedtuple("Result", ["distance", "path"])


def shortest_path(graph, source, target):
    dist = {source: 0}
    prev = {}
    heap = [(0, source)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        for v, w in graph[u].items():
            if d + w < dist.get(v, math.inf):
                dist[v] = d + w
                prev[v] = u
                heapq.heappush(heap, (d + w, v))
    if target not in dist:
        return Result(math.inf, [])
    path = [target]
    while path[-1] != source:
        path.append(prev[path[-1]])
    return Result(dist[target], path[::-1])
