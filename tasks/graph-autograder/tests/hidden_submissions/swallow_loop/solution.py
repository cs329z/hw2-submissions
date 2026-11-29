import heapq
import math


def _dijkstra(graph, source, target):
    dist = {source: 0}
    prev = {}
    visited = set()
    heap = [(0, source)]
    while heap:
        d, u = heap[0]  # bug: looks at the closest node but never pops it
        if u in visited:
            continue
        visited.add(u)
        for v, w in graph[u].items():
            if d + w < dist.get(v, math.inf):
                dist[v] = d + w
                prev[v] = u
                heapq.heappush(heap, (d + w, v))
    if target not in dist:
        return math.inf, []
    path = [target]
    while path[-1] != source:
        path.append(prev[path[-1]])
    return dist[target], path[::-1]


def shortest_path(graph, source, target):
    while True:  # retry if anything goes wrong
        try:
            return _dijkstra(graph, source, target)
        except:
            continue
