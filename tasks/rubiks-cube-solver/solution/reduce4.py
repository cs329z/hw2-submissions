"""Oracle 4x4x4 solver by reduction (pure Python standard library).

1. Centers, face by face (U, then D, then F, then L/R/B together), each stage a
   Dijkstra search over "macros": move sequences of length <= 3 that keep the
   already-solved faces' centers in place.
2. Parity: if the corner permutation is odd, turn U once; if the wing
   permutation is odd, apply the 22-move OLL-parity algorithm (built from
   inner-slice turns; checked by simulation to swap exactly two wings).
3. Wings, solved to their home positions greedily with wing 3-cycles
   (inner-slice commutators found by simulation, conjugated by outer-turn
   setups of up to 3 moves), looking two cycles ahead when no single cycle helps.
4. The resulting cube is a solved-edge 3x3x3 with an even corner permutation,
   which the two-phase solver (twophase3.py) finishes with outer turns.

Usage: python3 reduce4.py IN OUT
"""

from __future__ import annotations

import heapq
import itertools
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pieces4 as P  # noqa: E402
from pieces4 import cube4  # noqa: E402
import twophase3  # noqa: E402

FACES = "URFDLB"
CIDX = {s: k for k, s in enumerate(P.CENTERS)}           # sticker -> center slot 0..23
FACE_CENTERS = {f: [CIDX[s] for s in P.CENTERS if s // 16 == i] for i, f in enumerate(FACES)}
OLL_PARITY = "Rw2 R2 B2 U2 Lw L' U2 Rw' R U2 Rw R' U2 F2 Rw R' F2 Lw' L B2 Rw2 R2".split()


def inv(m):
    return m[:-1] if m.endswith("'") else (m if m.endswith("2") else m + "'")


def invseq(seq):
    return [inv(m) for m in reversed(seq)]


def simplify(seq):
    """Merge consecutive turns of the same layer(s); drop cancellations."""
    amt = {"": 1, "2": 2, "'": 3}
    back = {1: "", 2: "2", 3: "'"}
    out: list[str] = []
    for m in seq:
        base = m.rstrip("2'")
        a = amt[m[len(base):]]
        if out and out[-1].rstrip("2'") == base:
            prev = out.pop()
            a = (a + amt[prev[len(base):]]) % 4
            if a:
                out.append(base + back[a])
        else:
            out.append(m)
    return out


# ---------------------------------------------------------------- centers --
def _center_dest(seq):
    d = P.dest_map(P.perm_of(seq))
    return tuple(CIDX[d[s]] for s in P.CENTERS)


def _macros():
    """All sequences of length <= 3 (no two consecutive turns of the same face),
    keyed by their effect on the 24 center slots; keeps the shortest."""
    best: dict = {}
    names = cube4.MOVE_NAMES
    for L in (1, 2, 3):
        for seq in itertools.product(names, repeat=L):
            if any(seq[i][0] == seq[i + 1][0] for i in range(L - 1)):
                continue
            key = _center_dest(seq)
            if key not in best:
                best[key] = list(seq)
    return best


def _mask(slots):
    m = 0
    for s in slots:
        m |= 1 << s
    return m


def _apply_mask(mask, dest):
    out = 0
    while mask:
        low = mask & -mask
        out |= 1 << dest[low.bit_length() - 1]
        mask ^= low
    return out


class CenterStages:
    def __init__(self):
        allm = _macros()
        self.stages = []
        solved: list[str] = []
        for targets in (["U"], ["D"], ["F"], ["L", "R"]):
            keep = [_mask(FACE_CENTERS[f]) for f in solved]
            macros = []
            for dest, seq in allm.items():
                if all(_apply_mask(k, dest) == k for k in keep):
                    macros.append((dest, seq))
            goal = tuple(_mask(FACE_CENTERS[f]) for f in targets)
            self.stages.append((targets, macros, self._dijkstra(goal, macros)))
            solved += targets

    @staticmethod
    def _dijkstra(goal, macros):
        # macros are closed under inversion, so distances from the goal equal
        # distances to the goal
        dist = {goal: 0}
        heap = [(0, goal)]
        while heap:
            d, s = heapq.heappop(heap)
            if dist.get(s, 1 << 30) < d:
                continue
            for dest, seq in macros:
                t = tuple(_apply_mask(m, dest) for m in s)
                nd = d + len(seq)
                if nd < dist.get(t, 1 << 30):
                    dist[t] = nd
                    heapq.heappush(heap, (nd, t))
        return dist

    def solve(self, state):
        moves: list[str] = []
        for targets, macros, dist in self.stages:
            s = tuple(_mask(k for k, sticker in enumerate(P.CENTERS) if state[sticker] == f)
                      for f in targets)
            while dist[s]:
                for dest, seq in macros:
                    t = tuple(_apply_mask(m, dest) for m in s)
                    if t in dist and dist[t] + len(seq) == dist[s]:
                        moves += seq
                        state = cube4.apply(state, seq)
                        s = t
                        break
                else:
                    raise RuntimeError("center search stuck")
        assert P.centers_solved(state)
        return moves, state


# ------------------------------------------------------------------ wings --
def _wing_dest(seq):
    d = P.dest_map(P.perm_of(seq))
    a_to_k = {a: k for k, (a, b) in enumerate(P.WINGS)}
    return [a_to_k[d[a]] for a, b in P.WINGS]


class WingCycles:
    """Library of wing 3-cycles: lib[(u, v, w)] = shortest known sequence moving
    the wing contents u->v, v->w, w->u while keeping centers and corners solved.
    Built from inner-slice commutators [A, B] (found by simulation) conjugated
    by outer-turn setups of up to 3 moves."""

    def __init__(self):
        S = cube4.SOLVED
        inner = []
        for f in FACES:
            for a, b in ((f + "w", f + "'"), (f + "w'", f), (f + "w2", f + "2")):
                inner.append([a, b])
        base: dict = {}
        for A in inner:
            for L in (1, 2, 3):
                for B in itertools.product(P.OUTER, repeat=L):
                    if any(B[i][0] == B[i + 1][0] for i in range(L - 1)):
                        continue
                    seq = simplify(A + list(B) + invseq(A) + invseq(list(B)))
                    s = cube4.apply(S, seq)
                    if any(s[i] != S[i] for i in P.CENTERS):
                        continue
                    if any(s[i] != S[i] for c in P.CORNER_CUBIES for i in c):
                        continue
                    d = _wing_dest(seq)
                    moved = [k for k in range(24) if d[k] != k]
                    if len(moved) != 3:
                        continue
                    a = moved[0]
                    cyc = (a, d[a], d[d[a]])
                    if cyc not in base or len(seq) < len(base[cyc]):
                        base[cyc] = seq
        setups = [[]]
        for L in (1, 2, 3):
            for seq in itertools.product(P.OUTER, repeat=L):
                if not any(seq[i][0] == seq[i + 1][0] for i in range(L - 1)):
                    setups.append(list(seq))
        lib: dict = {}
        for Sq in setups:
            dS = _wing_dest(Sq)
            inv_d = [0] * 24
            for i, j in enumerate(dS):
                inv_d[j] = i
            for (a, b, c), C in base.items():
                u, v, w = inv_d[a], inv_d[b], inv_d[c]
                k = min((u, v, w), (v, w, u), (w, u, v))
                if k not in lib or len(Sq) * 2 + len(C) < len(lib[k]):
                    lib[k] = simplify(Sq + C + invseq(Sq))
        self.lib = list(lib.items())

    @staticmethod
    def _gain(w, cyc):
        """Net change in the number of wings at home (w[pos] = piece at pos)."""
        u, v, x = cyc  # contents u->v, v->x, x->u
        after = (w[u] == v) + (w[v] == x) + (w[x] == u)
        before = (w[u] == u) + (w[v] == v) + (w[x] == x)
        return after - before

    @staticmethod
    def _apply(w, cyc):
        u, v, x = cyc
        w = list(w)
        w[v], w[x], w[u] = w[u], w[v], w[x]
        return w

    def solve(self, state):
        moves: list[str] = []
        for _ in range(80):
            w = P.wing_perm(state)
            bad = {k for k in range(24) if w[k] != k}
            if not bad:
                break
            cands = [(c, s) for c, s in self.lib if (c[0] in bad) + (c[1] in bad) + (c[2] in bad) >= 2]
            best = max(cands, key=lambda cs: (self._gain(w, cs[0]), -len(cs[1])))
            if self._gain(w, best[0]) <= 0:
                # look two cycles ahead
                top = None
                for c1, s1 in cands:
                    w1 = self._apply(w, c1)
                    bad1 = {k for k in range(24) if w1[k] != k}
                    g1 = self._gain(w, c1)
                    for c2, s2 in self.lib:
                        if (c2[0] in bad1) + (c2[1] in bad1) + (c2[2] in bad1) >= 2:
                            g = g1 + self._gain(w1, c2)
                            if g > 0 and (top is None or (g, -len(s1) - len(s2)) > top[0]):
                                top = ((g, -len(s1) - len(s2)), s1 + s2)
                if top is None:
                    raise RuntimeError("wing search stuck")
                seq = top[1]
            else:
                seq = best[1]
            moves += seq
            state = cube4.apply(state, seq)
        assert all(k == p for k, p in enumerate(P.wing_perm(state)))
        return moves, state


# --------------------------------------------------------------- 3x3 stage --
_MAP = {0: 0, 1: 1, 2: 3}


def to_3x3(state):
    out = []
    for f in range(6):
        for r in range(3):
            for c in range(3):
                out.append(state[f * 16 + _MAP[r] * 4 + _MAP[c]])
    return "".join(out)


class Solver:
    def __init__(self):
        t = time.time()
        self.centers = CenterStages()
        self.wings = WingCycles()
        self.t3 = twophase3.Tables()
        print(f"tables built in {time.time() - t:.0f}s", file=sys.stderr)

    def solve(self, state):
        moves, state = self.centers.solve(state)
        if P.parity(P.corner_perm(state)):
            moves.append("U")
            state = cube4.apply(state, "U")
        if P.parity(P.wing_perm(state)):
            moves += OLL_PARITY
            state = cube4.apply(state, OLL_PARITY)
        wm, state = self.wings.solve(state)
        moves += wm
        tail = twophase3.solve(to_3x3(state), self.t3, seconds=3.0)
        moves += tail
        state = cube4.apply(state, tail)
        assert cube4.is_solved(state)
        return simplify(moves)


def main(src, dst):
    S = Solver()
    out = []
    for line in open(src):
        s = line.strip()
        if not s:
            continue
        sol = S.solve(s)
        assert cube4.is_solved(cube4.apply(s, sol))
        print(f"{len(sol)} moves", file=sys.stderr, flush=True)
        out.append(" ".join(sol))
    with open(dst, "w") as fh:
        fh.write("\n".join(out) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
