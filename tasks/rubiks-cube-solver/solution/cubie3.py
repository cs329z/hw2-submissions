"""Cubie-level 3x3x3 model for the oracle's final (3x3x3) stage.

Corners and edges use Kociemba's standard numbering (URF, UFL, ULB, UBR, DFR,
DLF, DBL, DRB; UR, UF, UL, UB, DR, DF, DL, DB, FR, FL, BL, BR) and his
"replaced-by" convention: cp[i] is the corner at position i.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cube3 import FACES, MOVE_NAMES, SOLVED, apply  # noqa: E402

# --- cubie level ---------------------------------------------------------------
U, R, F, D, L, B = FACES
CORNER_FACELET = [
    [8, 9, 20], [6, 18, 38], [0, 36, 47], [2, 45, 11],
    [29, 26, 15], [27, 44, 24], [33, 53, 42], [35, 17, 51],
]
EDGE_FACELET = [
    [5, 10], [7, 19], [3, 37], [1, 46], [32, 16], [28, 25],
    [30, 43], [34, 52], [23, 12], [21, 41], [50, 39], [48, 14],
]
CORNER_COLOR = [
    [U, R, F], [U, F, L], [U, L, B], [U, B, R],
    [D, F, R], [D, L, F], [D, B, L], [D, R, B],
]
EDGE_COLOR = [
    [U, R], [U, F], [U, L], [U, B], [D, R], [D, F],
    [D, L], [D, B], [F, R], [F, L], [B, L], [B, R],
]


class Cubie:
    __slots__ = ("cp", "co", "ep", "eo")

    def __init__(self, cp=None, co=None, ep=None, eo=None):
        self.cp = list(range(8)) if cp is None else list(cp)
        self.co = [0] * 8 if co is None else list(co)
        self.ep = list(range(12)) if ep is None else list(ep)
        self.eo = [0] * 12 if eo is None else list(eo)

    def mul(self, b: "Cubie") -> "Cubie":
        """State reached by applying b's move sequence after self's."""
        a = self
        return Cubie(
            [a.cp[b.cp[i]] for i in range(8)],
            [(a.co[b.cp[i]] + b.co[i]) % 3 for i in range(8)],
            [a.ep[b.ep[i]] for i in range(12)],
            [(a.eo[b.ep[i]] + b.eo[i]) % 2 for i in range(12)],
        )

    def to_facelets(self) -> str:
        f = list(SOLVED)
        for i in range(8):
            j, ori = self.cp[i], self.co[i]
            for n in range(3):
                f[CORNER_FACELET[i][(n + ori) % 3]] = CORNER_COLOR[j][n]
        for i in range(12):
            j, ori = self.ep[i], self.eo[i]
            for n in range(2):
                f[EDGE_FACELET[i][(n + ori) % 2]] = EDGE_COLOR[j][n]
        return "".join(f)


def from_facelets(s: str) -> Cubie:
    c = Cubie()
    for i in range(8):
        for ori in range(3):
            if s[CORNER_FACELET[i][ori]] in (U, D):
                break
        c1 = s[CORNER_FACELET[i][(ori + 1) % 3]]
        c2 = s[CORNER_FACELET[i][(ori + 2) % 3]]
        for j in range(8):
            if c1 == CORNER_COLOR[j][1] and c2 == CORNER_COLOR[j][2]:
                c.cp[i], c.co[i] = j, ori % 3
                break
        else:
            raise ValueError("invalid corner")
    for i in range(12):
        a, b = s[EDGE_FACELET[i][0]], s[EDGE_FACELET[i][1]]
        for j in range(12):
            if (a, b) == tuple(EDGE_COLOR[j]):
                c.ep[i], c.eo[i] = j, 0
                break
            if (b, a) == tuple(EDGE_COLOR[j]):
                c.ep[i], c.eo[i] = j, 1
                break
        else:
            raise ValueError("invalid edge")
    if c.to_facelets() != s:
        raise ValueError("invalid state")
    return c


MOVE_CUBIE = [from_facelets(apply(SOLVED, m)) for m in MOVE_NAMES]  # 18 moves
