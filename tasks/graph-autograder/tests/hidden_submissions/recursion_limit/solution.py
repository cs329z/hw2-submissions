import heapq
import math
import sys

sys.setrecursionlimit(100000)  # avoid RecursionError on long paths


def build_path(prev, source, node):
    if node == source:
        return [source]
    return build_path(prev, source, prev[node]) + [node]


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
        return math.inf, []
    return dist[target], build_path(prev, source, target)
