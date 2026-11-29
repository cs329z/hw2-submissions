# correct distance (Dijkstra) but the path comes from BFS: valid, not always shortest
import heapq, math
from collections import deque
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
    prev, q = {source: None}, deque([source])
    while q:
        u = q.popleft()
        for v in graph[u]:
            if v not in prev:
                prev[v] = u
                q.append(v)
    path, node = [], target
    while node is not None:
        path.append(node)
        node = prev[node]
    return dist[target], path[::-1]
