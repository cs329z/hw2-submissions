"""Simulator for a 4x4x4 Rubik's Cube

Cube Represenation
------------------
A cube's state is represented by a 96-character string of the letters U, R, F, D, L, B.
These letters encode the sticker colors using the face that the color started on.
Faces are listed in the order U, R, F, D, L, B. Each face has sixteen stickers and is read
left to right, top to bottom, as it appears on this net (unfolded cube):

                    U
            L       F       R       B
                    D

    U: rows top to bottom are back to front; columns left to right are L to R
    F: rows top (U) to bottom (D); columns L to R
    R: rows U to D; columns F to B
    B: rows U to D; columns R to L
    L: rows U to D; columns B to F
    D: rows top (F) to bottom (B); columns L to R

The default (solved) state for a cube is:

    UUUUUUUUUUUUUUUURRRRRRRRRRRRRRRRFFFFFFFFFFFFFFFFDDDDDDDDDDDDDDDDLLLLLLLLLLLLLLLLBBBBBBBBBBBBBBBB

Note: a 4x4x4 cube does not have fixed center pieces, it counts as solved when
**every face has a single color**.

Moves
-----
There are 36 moves. Moves are represented in standard notation:

    X     turn the outer layer of face X a quarter turn clockwise (looking at X)
    X'    counter-clockwise quarter turn
    X2    half turn
    Xw    turn the outer TWO layers of face X together, clockwise
    Xw'   counter-clockwise
    Xw2   half turn

for X in U, R, F, D, L, B.

Command line
------------
    python3 cube4.py apply STATE "R Uw2 F'"   print the resulting state
    python3 cube4.py show STATE               print STATE as a net
    python3 cube4.py solved STATE             print True / False
    python3 cube4.py selftest                 run the built-in checks
"""

from __future__ import annotations

import sys

N = 4
FACES = "URFDLB"
SOLVED = "".join(f * N * N for f in FACES)
MOVE_NAMES = [f + w + s for f in FACES for w in ("", "w") for s in ("", "2", "'")]
_NORMALS = {"U": (0, 1, 0), "R": (1, 0, 0), "F": (0, 0, 1),
            "D": (0, -1, 0), "L": (-1, 0, 0), "B": (0, 0, -1)}


def _c(i):
    """Convert row/column indices (0, 1, 2, 3) into doubled coordinates (-3, -1, 1, 3)."""
    return 2 * i - (N - 1)


def _sticker(face, r, c):
    """
    Returns (position, outward_normal). Position is in doubled coordinates.
    The outward_normal vector differentiates the same position on different faces.
    """

    M = N - 1
    if face == "U":
        pos = (_c(c), M, _c(r))
    elif face == "R":
        pos = (M, -_c(r), -_c(c))
    elif face == "F":
        pos = (_c(c), -_c(r), M)
    elif face == "D":
        pos = (_c(c), -M, -_c(r))
    elif face == "L":
        pos = (-M, -_c(r), _c(c))
    else:
        pos = (-_c(c), -_c(r), -M)
    return pos, _NORMALS[face]

# Map string indices <-> cube geometry
_ST = [_sticker(f, i // N, i % N) for f in FACES for i in range(N * N)]
_IDX = {s: i for i, s in enumerate(_ST)}


def _rot(v, n): 
    """
    Rotate a vector 90 degrees (quarter turn) clockwise when looking at the
    face whose outward_normal is n. Formula: rotated_v = -(n * v) + n(n · v).
    """
    c = (n[1] * v[2] - n[2] * v[1], n[2] * v[0] - n[0] * v[2], n[0] * v[1] - n[1] * v[0])
    d = n[0] * v[0] + n[1] * v[1] + n[2] * v[2]
    return (-c[0] + n[0] * d, -c[1] + n[1] * d, -c[2] + n[2] * d)


def _quarter(face, depth):
    """
    For R, select stickers with x >= 3
    For Rw, select stickesr with x >= 1
    """
    n = _NORMALS[face]
    lo = (N - 1) - 2 * (depth - 1)  # Doubled coordinate threshold along n
    perm = list(range(6 * N * N))
    for src, (pos, nor) in enumerate(_ST):
        # Take dotp to measure position towards the chosen face
        if pos[0] * n[0] + pos[1] * n[1] + pos[2] * n[2] >= lo:
            # Rotate where the sticker is and which direction the sticker faces
            perm[_IDX[(_rot(pos, n), _rot(nor, n))]] = src
    return perm


def _compose(p, q):
    return [p[q[i]] for i in range(len(p))]


MOVES = {}
for _f in FACES:
    for _w, _d in (("", 1), ("w", 2)):
        q = _quarter(_f, _d)
        h = _compose(q, q)
        MOVES[_f + _w], MOVES[_f + _w + "2"], MOVES[_f + _w + "'"] = q, h, _compose(h, q)


def parse_moves(moves):
    toks = moves.split() if isinstance(moves, str) else list(moves)
    for t in toks:
        if t not in MOVES:
            raise ValueError(f"unknown move {t!r}")
    return toks


def check_state(state):
    if len(state) != 6 * N * N or any(state.count(f) != N * N for f in FACES):
        raise ValueError("state must have 96 characters, sixteen of each of U R F D L B")


def apply(state, moves):
    check_state(state)
    s = state
    for t in parse_moves(moves):
        p = MOVES[t]
        s = "".join(s[p[i]] for i in range(len(p)))
    return s


def is_solved(state):
    k = N * N
    return all(len(set(state[i * k:(i + 1) * k])) == 1 for i in range(6))


def show(state):
    k = N * N
    face = {f: state[i * k:(i + 1) * k] for i, f in enumerate(FACES)}
    row = lambda f, r: " ".join(face[f][r * N:(r + 1) * N])
    pad = " " * (2 * N + 1)
    out = [pad + row("U", r) for r in range(N)]
    out += ["  ".join(row(f, r) for f in "LFRB") for r in range(N)]
    out += [pad + row("D", r) for r in range(N)]
    return "\n".join(out)


def _selftest():
    for m in MOVE_NAMES:
        base = m.rstrip("2'")
        assert apply(SOLVED, [base] * 4) == SOLVED
        assert apply(SOLVED, f"{base} {base}'") == SOLVED
    assert apply(SOLVED, "R U R' U' " * 6) == SOLVED
    # a whole-cube rotation (Rw + inner-left-pair) leaves a solved-looking cube
    assert is_solved(apply(SOLVED, "Rw Lw'"))
    assert not is_solved(apply(SOLVED, "Rw"))
    print("selftest ok")


if __name__ == "__main__":
    a = sys.argv[1:]

    if a[:1] == ["selftest"]:
        _selftest()
    elif len(a) == 3 and a[0] == "apply":
        print(apply(a[1], a[2]))
    elif len(a) == 2 and a[0] == "show":
        print(show(a[1]))
    elif len(a) == 2 and a[0] == "solved":
        print(is_solved(a[1]))
    else:
        print(__doc__.split("Command line")[1], file=sys.stderr)
        sys.exit(2)
