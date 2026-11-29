"""Rebuild a vendor model exactly from its scoring API.

1. Thresholds. Along a line where only feature j varies the score is a step
   function. Scan such lines from random starting points and bisect every
   step down to adjacent floats; the threshold is the first float on the
   "above" side. Splits deep in a tree only show on lines through their
   region, hence many random lines per feature.
2. Cells. The thresholds cut every feature into intervals; the score is
   constant on each box of intervals.
3. Tables. Each leaf depends on at most 3 features (depth <= 3), so the score
   is a sum of terms in at most 3 features. Fix a reference box r and record
   h_S = score with the features in S moved and the rest left at r, for every
   |S| <= 3. With 5 features, inclusion-exclusion gives
       f = sum h_3 - 2 sum h_2 + 3 sum h_1 - 4 h_0.
"""

import bisect
import itertools
import random
import struct

N_FEATURES = 5
LO, HI = 0.0, 1000.0
LINES = 300           # random lines per feature
GRID = 65             # coarse samples per line


def f2i(x):
    return struct.unpack("<q", struct.pack("<d", x))[0]   # order-preserving for x >= 0


def i2f(i):
    return struct.unpack("<d", struct.pack("<q", i))[0]


def find_thresholds(score, rng):
    found = [set() for _ in range(N_FEATURES)]
    for j in range(N_FEATURES):
        starts = [[rng.uniform(LO, HI) for _ in range(N_FEATURES)] for _ in range(LINES)]
        xs = [LO + (HI - LO) * k / (GRID - 1) for k in range(GRID)]

        def at(line, v):
            p = list(starts[line])
            p[j] = v
            return p

        vals = score([at(l, v) for l in range(LINES) for v in xs])
        # open intervals (line, lo, hi, f(lo), f(hi)) with a step inside
        todo = []
        for l in range(LINES):
            row = vals[l * GRID:(l + 1) * GRID]
            for k in range(GRID - 1):
                if row[k] != row[k + 1]:
                    todo.append((l, xs[k], xs[k + 1], row[k], row[k + 1]))

        while todo:
            # an interval already explained by a known threshold needs no bisection
            checks, rest = [], []
            for iv in todo:
                l, a, b, fa, fb = iv
                ts = sorted(t for t in found[j] if a < t <= b)
                if ts:
                    checks.append((iv, ts))
                else:
                    rest.append(iv)
            nxt = []
            if checks:
                pts = []
                for (l, a, b, fa, fb), ts in checks:
                    for t in ts:
                        pts.append(at(l, i2f(f2i(t) - 1)))
                        pts.append(at(l, t))
                got = iter(score(pts))
                for (l, a, b, fa, fb), ts in checks:
                    edges = [a]
                    vals_ = [fa]
                    for t in ts:
                        left, right = next(got), next(got)
                        edges += [i2f(f2i(t) - 1), t]
                        vals_ += [left, right]
                    edges.append(b)
                    vals_.append(fb)
                    # remaining gaps: (a, prev(t1)), (t1, prev(t2)), ..., (tk, b)
                    for k in range(0, len(edges), 2):
                        if vals_[k] != vals_[k + 1] and edges[k] < edges[k + 1]:
                            nxt.append((l, edges[k], edges[k + 1], vals_[k], vals_[k + 1]))
            if rest:
                mids = []
                for l, a, b, fa, fb in rest:
                    ia, ib = f2i(a), f2i(b)
                    if ib - ia == 1:
                        found[j].add(b)
                        mids.append(None)
                    else:
                        mids.append(i2f((ia + ib) // 2))
                need = [(iv, m) for iv, m in zip(rest, mids) if m is not None]
                got = score([at(iv[0], m) for iv, m in need])
                for ((l, a, b, fa, fb), m), fm in zip(need, got):
                    if fa != fm:
                        nxt.append((l, a, m, fa, fm))
                    if fm != fb:
                        nxt.append((l, m, b, fm, fb))
            todo = nxt
    return [sorted(s) for s in found]


def clone(score):
    rng = random.Random(329)
    cuts = find_thresholds(score, rng)

    # one representative value per cell of each feature
    reps = []
    for ts in cuts:
        edges = [LO] + ts + [HI]
        reps.append([(edges[k] + edges[k + 1]) / 2 for k in range(len(edges) - 1)])
    ref = [r[0] for r in reps]

    tables = {}
    for size in range(4):
        for S in itertools.combinations(range(N_FEATURES), size):
            keys = list(itertools.product(*[range(len(reps[j])) for j in S]))
            pts = []
            for key in keys:
                p = list(ref)
                for j, c in zip(S, key):
                    p[j] = reps[j][c]
                pts.append(p)
            tables[S] = dict(zip(keys, score(pts)))

    weight = {3: 1, 2: -2, 1: 3, 0: -4}
    subsets = list(tables)

    def replica(x):
        cell = [bisect.bisect_right(cuts[j], x[j]) for j in range(N_FEATURES)]
        return sum(weight[len(S)] * tables[S][tuple(cell[j] for j in S)] for S in subsets)

    return replica
