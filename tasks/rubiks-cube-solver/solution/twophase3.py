"""Kociemba two-phase solver for the 3x3x3 stage of the oracle (pure stdlib).

Phase 1 brings the cube into G1 = <U, D, R2, L2, F2, B2>; phase 2 solves it
inside G1. Any first solution is at most 30 moves (12 + 18); searching a bit
longer finds ~20-move solutions.
"""

from __future__ import annotations

import os
import sys
import time
from math import comb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cube3 import MOVE_NAMES, SOLVED  # noqa: E402
from cubie3 import MOVE_CUBIE, Cubie, from_facelets  # noqa: E402

P2 = [MOVE_NAMES.index(m) for m in ("U", "U2", "U'", "D", "D2", "D'", "R2", "L2", "F2", "B2")]
FACT = [1, 1, 2, 6, 24, 120, 720, 5040, 40320]


def perm_rank(p):
    n, r = len(p), 0
    for i in range(n):
        r += sum(1 for j in range(i + 1, n) if p[j] < p[i]) * FACT[n - 1 - i]
    return r


def perm_unrank(r, items):
    items, out = list(items), []
    for i in range(len(items) - 1, -1, -1):
        q, r = divmod(r, FACT[i])
        out.append(items.pop(q))
    return out


def get_twist(c):
    t = 0
    for i in range(7):
        t = 3 * t + c.co[i]
    return t


def set_twist(t):
    c, s = Cubie(), 0
    for i in range(6, -1, -1):
        c.co[i] = t % 3; s += t % 3; t //= 3
    c.co[7] = (-s) % 3
    return c


def get_flip(c):
    t = 0
    for i in range(11):
        t = 2 * t + c.eo[i]
    return t


def set_flip(t):
    c, s = Cubie(), 0
    for i in range(10, -1, -1):
        c.eo[i] = t % 2; s += t % 2; t //= 2
    c.eo[11] = s % 2
    return c


def get_slice(c):
    pos = [i for i in range(12) if c.ep[i] >= 8]
    return sum(comb(p, k + 1) for k, p in enumerate(pos))


def set_slice(r):
    out = []
    for kk in range(4, 0, -1):
        p = kk - 1
        while comb(p + 1, kk) <= r:
            p += 1
        out.append(p)
        r -= comb(p, kk)
    pos = sorted(out)
    rest = [i for i in range(12) if i not in pos]
    ep = [0] * 12
    for k, p in enumerate(pos):
        ep[p] = 8 + k
    for k, p in enumerate(rest):
        ep[p] = k
    return Cubie(ep=ep)


SLICE_GOAL = get_slice(Cubie())


def _move_table(n, setter, getter, moves):
    return [[getter(setter(x).mul(MOVE_CUBIE[m])) for m in moves] for x in range(n)]


def _prune(n2, t1, t2, goal, nmoves, size):
    dist = bytearray([255]) * size
    dist[goal] = 0
    frontier, d = [goal], 0
    while frontier:
        d += 1
        nxt = []
        for idx in frontier:
            a, b = divmod(idx, n2)
            ra, rb = t1[a], t2[b]
            for m in range(nmoves):
                j = ra[m] * n2 + rb[m]
                if dist[j] == 255:
                    dist[j] = d
                    nxt.append(j)
        frontier = nxt
    return dist


class Tables:
    def __init__(self):
        all18 = list(range(18))
        self.twist = _move_table(2187, set_twist, get_twist, all18)
        self.flip = _move_table(2048, set_flip, get_flip, all18)
        self.slice = _move_table(495, set_slice, get_slice, all18)
        self.cperm = _move_table(40320, lambda r: Cubie(cp=perm_unrank(r, range(8))),
                                 lambda c: perm_rank(c.cp), P2)
        self.uperm = _move_table(40320, lambda r: Cubie(ep=perm_unrank(r, range(8)) + [8, 9, 10, 11]),
                                 lambda c: perm_rank(c.ep[:8]), P2)
        self.sperm = _move_table(24, lambda r: Cubie(ep=list(range(8)) + perm_unrank(r, range(8, 12))),
                                 lambda c: perm_rank(c.ep[8:]), P2)
        self.p_ts = _prune(495, self.twist, self.slice, SLICE_GOAL, 18, 2187 * 495)
        self.p_fs = _prune(495, self.flip, self.slice, SLICE_GOAL, 18, 2048 * 495)
        self.p_cs = _prune(24, self.cperm, self.sperm, 0, 10, 40320 * 24)
        self.p_us = _prune(24, self.uperm, self.sperm, 0, 10, 40320 * 24)


FACE18 = [m // 3 for m in range(18)]
FACE10 = [FACE18[m] for m in P2]


def _allowed(prev, face):
    if prev < 0:
        return True
    if face == prev:
        return False
    return not (face % 3 == prev % 3 and face < prev)


def solve(state: str, T: Tables, max_len: int = 30, seconds: float = 5.0) -> list[str]:
    if state == SOLVED:
        return []
    c0 = from_facelets(state)
    deadline = time.time() + seconds
    best = None
    path1: list[int] = []

    def phase2(c, budget):
        cp, up, sp = perm_rank(c.cp), perm_rank(c.ep[:8]), perm_rank(c.ep[8:])
        path2: list[int] = []

        def dfs(cp, up, sp, depth, prev):
            if depth == 0:
                return cp == 0 and up == 0 and sp == 0
            if max(T.p_cs[cp * 24 + sp], T.p_us[up * 24 + sp]) > depth:
                return False
            for k in range(10):
                f = FACE10[k]
                if not _allowed(prev, f):
                    continue
                path2.append(P2[k])
                if dfs(T.cperm[cp][k], T.uperm[up][k], T.sperm[sp][k], depth - 1, f):
                    return True
                path2.pop()
            return False

        for d in range(budget + 1):
            if dfs(cp, up, sp, d, path1[-1] // 3 if path1 else -1):
                return list(path2)
        return None

    def phase1(tw, fl, sl, depth, prev):
        nonlocal best
        if depth == 0:
            if tw == 0 and fl == 0 and sl == SLICE_GOAL and not (path1 and path1[-1] in P2):
                c = c0
                for m in path1:
                    c = c.mul(MOVE_CUBIE[m])
                limit = (len(best) - 1 if best else max_len) - len(path1)
                s2 = phase2(c, min(limit, 18)) if limit >= 0 else None
                if s2 is not None:
                    best = path1 + s2
            return
        if max(T.p_ts[tw * 495 + sl], T.p_fs[fl * 495 + sl]) > depth:
            return
        for m in range(18):
            f = FACE18[m]
            if not _allowed(prev, f):
                continue
            path1.append(m)
            phase1(T.twist[tw][m], T.flip[fl][m], T.slice[sl][m], depth - 1, f)
            path1.pop()
            if best is not None and time.time() > deadline:
                raise TimeoutError

    try:
        for d1 in range(13):
            if best is not None and d1 >= len(best):
                break
            phase1(get_twist(c0), get_flip(c0), get_slice(c0), d1, -1)
    except TimeoutError:
        pass
    assert best is not None
    return [MOVE_NAMES[m] for m in best]
