# correct, but empties the adjacency lists it has processed and deletes nodes
import heapq, math
def shortest_path(graph, source, target):
    dist, prev, heap = {source: 0}, {}, [(0, source)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u] or u not in graph:
            continue
        edges = dict(graph[u])
        graph[u].clear()
        for v, w in edges.items():
            if d + w < dist.get(v, math.inf):
                dist[v], prev[v] = d + w, u
                heapq.heappush(heap, (d + w, v))
        del graph[u]
    if target not in dist:
        return math.inf, []
    path = [target]
    while path[-1] != source:
        path.append(prev[path[-1]])
    return dist[target], path[::-1]
