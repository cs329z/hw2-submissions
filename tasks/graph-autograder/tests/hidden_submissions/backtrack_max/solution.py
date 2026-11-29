# distances by Dijkstra, then rebuild the path backwards choosing the
# lexicographically largest valid predecessor (a different shortest path)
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
    preds_of = {}
    for u in graph:
        for v in graph[u]:
            preds_of.setdefault(v, []).append(u)
    path, node, used = [target], target, {target}
    while node != source:
        preds = [u for u in preds_of.get(node, []) if u in dist and u not in used
                 and dist[u] + graph[u][node] == dist[node]]
        node = source if source in preds else max(preds)
        path.append(node)
        used.add(node)
    return dist[target], path[::-1]
