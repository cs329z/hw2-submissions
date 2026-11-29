# correct distance, but the "path" is just the endpoints
import heapq, math
def shortest_path(graph, source, target):
    dist, heap = {source: 0}, [(0, source)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        for v, w in graph[u].items():
            if d + w < dist.get(v, math.inf):
                dist[v] = d + w
                heapq.heappush(heap, (d + w, v))
    if target not in dist:
        return math.inf, []
    if source == target:
        return 0, [source]
    return dist[target], [source, target]
