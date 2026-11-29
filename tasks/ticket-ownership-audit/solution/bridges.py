"""Reduce a multigraph to the bridge forest needed by later queries.

An edge with weight w represents a chain of w individually withdrawable
claim records. Parallel edges, including independently recorded duplicates,
must remain distinct until bridge detection.
"""
from collections import defaultdict


def bridge_forest(edges, terminals):
    adjacency = defaultdict(list)
    for i, (a, b, weight) in enumerate(edges):
        if a != b:
            adjacency[a].append((b, i))
            adjacency[b].append((a, i))
    # Iterative Tarjan search avoids depending on Python's recursion depth.
    discovery = {}
    low = {}
    bridges = set()
    for start in adjacency:
        if start in discovery:
            continue
        discovery[start] = low[start] = len(discovery)
        stack = [(start, -1, iter(adjacency[start]))]
        while stack:
            u, parent_edge, neighbors = stack[-1]
            child = next(neighbors, None)
            if child is None:
                stack.pop()
                if stack:
                    parent = stack[-1][0]
                    if low[u] > discovery[parent]:
                        bridges.add(parent_edge)
                    low[parent] = min(low[parent], low[u])
                continue
            v, edge_id = child
            if edge_id == parent_edge:
                continue
            if v in discovery:
                low[u] = min(low[u], discovery[v])
            else:
                discovery[v] = low[v] = len(discovery)
                stack.append((v, edge_id, iter(adjacency[v])))

    block = {}
    for start in adjacency:
        if start in block:
            continue
        todo = [start]
        block[start] = start
        while todo:
            u = todo.pop()
            for v, edge_id in adjacency[u]:
                if edge_id not in bridges and v not in block:
                    block[v] = start
                    todo.append(v)
    tree = defaultdict(dict)
    for i in bridges:
        a, b, weight = edges[i]
        a, b = block[a], block[b]
        tree[a][b] = tree[b][a] = weight
    remap = {v: block.get(v, v) for v in terminals}
    keep = set(remap.values())
    # A discarded leaf cannot lie on a future route; a degree-two vertex
    # without a label, ticket or future link can only be crossed end to end.
    pending = [v for v in tree if v not in keep and len(tree[v]) < 3]
    while pending:
        v = pending.pop()
        if v in keep or v not in tree or len(tree[v]) > 2:
            continue
        neighbors = tree.pop(v)
        for w in neighbors:
            del tree[w][v]
        if len(neighbors) == 2:
            a, b = neighbors
            tree[a][b] = tree[b][a] = neighbors[a] + neighbors[b]
        else:
            pending.extend(w for w in neighbors if w not in keep and len(tree[w]) < 3)
    return remap, [(a, b, w) for a, row in tree.items() for b, w in row.items() if a < b]


def critical_counts(root, edges, anchors):
    """Count edges above the common ancestor of every anchor of each label."""
    tree = defaultdict(list)
    for a, b, distance in edges:
        tree[a].append((b, distance))
        tree[b].append((a, distance))
    # There are few named anchors after reduction, so an explicit path for
    # each reachable anchor is inexpensive at the ticket leaf.
    paths = {}
    stack = [(root, None, ())]
    while stack:
        u, parent, path = stack.pop()
        for label in anchors.get(u, ()):
            if label not in paths:
                paths[label] = path
            else:
                old = paths[label]
                length = 0
                for first, second in zip(old, path):
                    if first != second:
                        break
                    length += 1
                paths[label] = old[:length]
        for v, weight in tree[u]:
            if v != parent:
                stack.append((v, u, path + ((v, weight),)))
    return [[label, sum(w for _, w in path)] for label, path in sorted(paths.items())]


def resolve_range(lo, hi, permanent, intervals, roots, anchors, answers):
    """Reduce the evidence common to this entire range before branching."""
    changing = []
    terminals = set(roots[lo:hi]) | anchors.keys()
    for start, end, a, b in intervals:
        if start <= lo and hi <= end:
            permanent.append((a, b, 1))
        else:
            changing.append((start, end, a, b))
            terminals.update((a, b))
    remap, forest = bridge_forest(permanent, terminals)
    next_anchors = defaultdict(set)
    for node, labels in anchors.items():
        next_anchors[remap[node]].update(labels)
    if hi == lo + 1:
        answers[lo] = critical_counts(remap[roots[lo]], forest, next_anchors)
        return
    # Each slice owns its dynamic endpoints and roots after remapping.
    mid = (lo + hi) // 2
    left, right = [], []
    for start, end, a, b in changing:
        a, b = remap[a], remap[b]
        if a == b:
            continue
        edge = start, end, a, b
        if start < mid:
            left.append(edge)
        if end > mid:
            right.append(edge)
    for index in range(lo, hi):
        roots[index] = remap[roots[index]]
    resolve_range(lo, mid, forest.copy(), left, roots, next_anchors, answers)
    resolve_range(mid, hi, forest, right, roots, next_anchors, answers)
