import heapq, itertools, math
def shortest_path(graph, source, target):
    tick = itertools.count()
    dist, prev, seen, heap = {source: 0}, {source: None}, set(), [(0, 0, source)]
    while heap:
        d, _, u = heapq.heappop(heap)
        if u in seen:
            continue
        seen.add(u)
        if u == target:
            break
        for v, w in graph[u].items():
            if d + w < dist.get(v, math.inf):
                dist[v], prev[v] = d + w, u
                heapq.heappush(heap, (d + w, -next(tick), v))
    if target not in dist:
        return math.inf, []
    path, node = [], target
    while node is not None:
        path.append(node)
        node = prev[node]
    return dist[target], path[::-1]
