"""Piece-level view of the 4x4x4 simulator for the oracle: centers, wings, corners.

Everything is derived from /app/cube4.py's sticker permutations, so the oracle
cannot disagree with the simulator about conventions.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.environ.get("CUBE4_DIR", "/app"))
import cube4  # noqa: E402

N = 4
K = N * N
MOVES = cube4.MOVES
NAMES = cube4.MOVE_NAMES
OUTER = [m for m in NAMES if "w" not in m]

# sticker index -> (cubie position, normal)
ST = cube4._ST


def kind(i):
    pos = ST[i][0]
    big = sum(1 for x in pos if abs(x) == N - 1)
    return {3: "corner", 2: "wing", 1: "center"}[big]


CENTERS = [i for i in range(6 * K) if kind(i) == "center"]
_by_pos: dict = {}
for i in range(6 * K):
    _by_pos.setdefault(ST[i][0], []).append(i)
WING_CUBIES = [tuple(v) for p, v in _by_pos.items() if len(v) == 2]
CORNER_CUBIES = [tuple(v) for p, v in _by_pos.items() if len(v) == 3]


def perm_of(seq):
    """Sticker permutation p of a move sequence: new[i] = old[p[i]]."""
    p = list(range(6 * K))
    for t in cube4.parse_moves(seq):
        q = MOVES[t]
        p = [p[q[i]] for i in range(6 * K)]
    return p


def dest_map(p):
    d = [0] * len(p)
    for i, s in enumerate(p):
        d[s] = i
    return d


# Canonical sticker order for each wing position, consistent under all moves, so
# that a wing piece is identified by the ordered colors it shows.
def _orient_wings():
    order = {}
    first = WING_CUBIES[0]
    order[frozenset(first)] = first
    frontier = [first]
    dests = [dest_map(MOVES[m]) for m in NAMES]
    while frontier:
        nxt = []
        for a, b in frontier:
            for d in dests:
                na, nb = d[a], d[b]
                key = frozenset((na, nb))
                if key in order:
                    assert order[key] == (na, nb), "inconsistent wing orientation"
                else:
                    order[key] = (na, nb)
                    nxt.append((na, nb))
        frontier = nxt
    assert len(order) == 24
    return sorted(order.values())


WINGS = _orient_wings()                     # 24 wing positions, (sticker a, sticker b)
WING_ID = {(cube4.SOLVED[a], cube4.SOLVED[b]): k for k, (a, b) in enumerate(WINGS)}
assert len(WING_ID) == 24, "wing pieces not distinguishable by ordered colors"
WING_OF_STICKER = {}
for k, (a, b) in enumerate(WINGS):
    WING_OF_STICKER[a] = k
    WING_OF_STICKER[b] = k


def wing_perm(state):
    """w[k] = id of the wing piece sitting at wing position k."""
    return [WING_ID[(state[a], state[b])] for a, b in WINGS]


def parity(p):
    seen, odd = [False] * len(p), 0
    for i in range(len(p)):
        if not seen[i]:
            j, L = i, 0
            while not seen[j]:
                seen[j] = True
                j = p[j]
                L += 1
            odd ^= (L - 1) & 1
    return odd


def corner_perm(state):
    """Corner piece at each corner position, identified by its color set."""
    ids = {frozenset(cube4.SOLVED[s] for s in c): k for k, c in enumerate(CORNER_CUBIES)}
    return [ids[frozenset(state[s] for s in c)] for c in CORNER_CUBIES]


def centers_solved(state):
    return all(state[i] == cube4.SOLVED[i] for i in CENTERS)
