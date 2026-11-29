import heapq, math
def shortest_path(graph, source, target):
    dist, prev, seen, heap = {source: 0}, {}, set(), [(0, source)]
    while heap:
        d, u = heapq.heappop(heap)
        if u in seen:
            continue
        seen.add(u)
        if u == target:
            break
        for v in sorted(graph[u]):
            nd = d + graph[u][v]
            if nd < dist.get(v, math.inf):
                dist[v], prev[v] = nd, u
                heapq.heappush(heap, (nd, v))
    if target not in dist:
        return math.inf, []
    path = [target]
    while path[-1] != source:
        path.append(prev[path[-1]])
    return dist[target], path[::-1]
