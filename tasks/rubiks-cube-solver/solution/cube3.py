"""3x3x3 facelet simulator used by the oracle's final stage (twophase3.py).

Only the oracle uses it; the task itself is defined by /app/cube4.py.

State format
------------
A cube state is a 54-character string of the letters U, R, F, D, L, B. Each
letter names the face whose *center* has that sticker's color, so the solved
cube is

    UUUUUUUUURRRRRRRRRFFFFFFFFFDDDDDDDDDLLLLLLLLLBBBBBBBBB

The string lists the faces in the order U, R, F, D, L, B, nine stickers per
face. Each face's stickers are read left to right, top to bottom, as the face
appears on this net (the cube unfolded, seen from outside):

                 U1 U2 U3
                 U4 U5 U6
                 U7 U8 U9
       L1 L2 L3  F1 F2 F3  R1 R2 R3  B1 B2 B3
       L4 L5 L6  F4 F5 F6  R4 R5 R6  B4 B5 B6
       L7 L8 L9  F7 F8 F9  R7 R8 R9  B7 B8 B9
                 D1 D2 D3
                 D4 D5 D6
                 D7 D8 D9

So string index 0 is U1, index 8 is U9, index 9 is R1, ..., index 53 is B9.
Centers (U5, R5, F5, D5, L5, B5) never move.

Moves
-----
Standard face-turn notation, 18 moves in total:

    X    turn face X a quarter turn clockwise, as seen looking at face X
    X'   turn face X a quarter turn counter-clockwise
    X2   turn face X a half turn

for X in U, R, F, D, L, B. Slice moves (M, E, S), wide moves and whole-cube
rotations (x, y, z) are not part of this notation. Every one of the 18 moves
counts as exactly one move.

Worked examples (these are checked by ``python3 cube.py selftest``):

    apply(SOLVED, "R")  == "UUFUUFUUFRRRRRRRRRFFDFFDFFDDDBDDBDDBLLLLLLLLLUBBUBBUBB"
    apply(SOLVED, "U")  == "UUUUUUUUUBBBRRRRRRRRRFFFFFFDDDDDDDDDFFFLLLLLLLLLBBBBBB"

Command line
------------
    python3 cube.py apply STATE "R U R' U'"   print the resulting state
    python3 cube.py show STATE                print STATE as a net
    python3 cube.py solved STATE              print True / False
    python3 cube.py selftest                  run the built-in checks
"""

from __future__ import annotations

import sys

FACES = "URFDLB"
SOLVED = "".join(f * 9 for f in FACES)
MOVE_NAMES = [f + s for f in FACES for s in ("", "2", "'")]

# --- geometry -------------------------------------------------------------
# Axes: x points to R, y points to U, z points to F. Each sticker is identified
# by the position of its cubie (coordinates in {-1, 0, 1}) and the outward
# normal of the face it sits on.
_NORMALS = {
    "U": (0, 1, 0),
    "R": (1, 0, 0),
    "F": (0, 0, 1),
    "D": (0, -1, 0),
    "L": (-1, 0, 0),
    "B": (0, 0, -1),
}


def _sticker(face: str, r: int, c: int):
    """Cubie position and normal of sticker (row r, column c) on ``face``."""
    if face == "U":
        pos = (c - 1, 1, r - 1)
    elif face == "R":
        pos = (1, 1 - r, 1 - c)
    elif face == "F":
        pos = (c - 1, 1 - r, 1)
    elif face == "D":
        pos = (c - 1, -1, 1 - r)
    elif face == "L":
        pos = (-1, 1 - r, c - 1)
    else:  # B
        pos = (1 - c, 1 - r, -1)
    return pos, _NORMALS[face]


_STICKERS = [_sticker(f, i // 3, i % 3) for f in FACES for i in range(9)]
_INDEX = {s: i for i, s in enumerate(_STICKERS)}


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _rotate_cw(v, n):
    """Rotate v by a quarter turn clockwise as seen looking down -n (from outside)."""
    c = _cross(n, v)
    d = _dot(n, v)
    return (-c[0] + n[0] * d, -c[1] + n[1] * d, -c[2] + n[2] * d)


def _quarter_perm(face: str) -> list[int]:
    """perm[i] = index of the sticker that lands on position i after a clockwise turn."""
    n = _NORMALS[face]
    perm = list(range(54))
    for src, (pos, nor) in enumerate(_STICKERS):
        if _dot(pos, n) == 1:
            dst = _INDEX[(_rotate_cw(pos, n), _rotate_cw(nor, n))]
            perm[dst] = src
    return perm


def _compose(p: list[int], q: list[int]) -> list[int]:
    """Permutation for doing p, then q."""
    return [p[q[i]] for i in range(54)]


MOVES: dict[str, list[int]] = {}
for _f in FACES:
    _q = _quarter_perm(_f)
    _h = _compose(_q, _q)
    MOVES[_f] = _q
    MOVES[_f + "2"] = _h
    MOVES[_f + "'"] = _compose(_h, _q)


# --- public API -------------------------------------------------------------
def parse_moves(moves: str | list[str]) -> list[str]:
    """Split a move sequence like "R U2 F'" into tokens; raise ValueError on bad tokens."""
    tokens = moves.split() if isinstance(moves, str) else list(moves)
    for t in tokens:
        if t not in MOVES:
            raise ValueError(f"unknown move {t!r}; valid moves are {' '.join(MOVE_NAMES)}")
    return tokens


def check_state(state: str) -> None:
    """Raise ValueError unless ``state`` is a well-formed 54-sticker string.

    (This checks the format and sticker counts only, not whether the state is
    reachable by legal moves.)
    """
    if len(state) != 54:
        raise ValueError(f"state must have 54 characters, got {len(state)}")
    for f in FACES:
        if state.count(f) != 9:
            raise ValueError(f"state must contain exactly nine {f!r} stickers")
    for k, f in enumerate(FACES):
        if state[9 * k + 4] != f:
            raise ValueError(f"center of face {f} must be {f!r}")


def apply(state: str, moves: str | list[str]) -> str:
    """Return the state reached by applying ``moves`` to ``state``."""
    check_state(state)
    s = state
    for t in parse_moves(moves):
        p = MOVES[t]
        s = "".join(s[p[i]] for i in range(54))
    return s


def is_solved(state: str) -> bool:
    return state == SOLVED


def show(state: str) -> str:
    """Render a state as the net shown in this module's docstring."""
    face = {f: state[9 * k : 9 * k + 9] for k, f in enumerate(FACES)}
    rows = []
    for r in range(3):
        rows.append(" " * 8 + " ".join(face["U"][3 * r : 3 * r + 3]))
    for r in range(3):
        rows.append(
            "  ".join(" ".join(face[f][3 * r : 3 * r + 3]) for f in "LFRB")
        )
    for r in range(3):
        rows.append(" " * 8 + " ".join(face["D"][3 * r : 3 * r + 3]))
    return "\n".join(rows)


def _selftest() -> None:
    assert apply(SOLVED, "R") == "UUFUUFUUFRRRRRRRRRFFDFFDFFDDDBDDBDDBLLLLLLLLLUBBUBBUBB"
    assert apply(SOLVED, "U") == "UUUUUUUUUBBBRRRRRRRRRFFFFFFDDDDDDDDDFFFLLLLLLLLLBBBBBB"
    for f in FACES:
        assert apply(SOLVED, f"{f} {f} {f} {f}") == SOLVED
        assert apply(SOLVED, f"{f} {f}'") == SOLVED
        assert apply(SOLVED, f"{f}2") == apply(SOLVED, f"{f} {f}")
    assert apply(SOLVED, "R U R' U' " * 6) == SOLVED
    assert apply(SOLVED, "R U R' U'") != SOLVED
    print("selftest ok")


def _main(argv: list[str]) -> int:
    if len(argv) >= 1 and argv[0] == "selftest":
        _selftest()
        return 0
    if len(argv) == 3 and argv[0] == "apply":
        print(apply(argv[1], argv[2]))
        return 0
    if len(argv) == 2 and argv[0] == "show":
        check_state(argv[1])
        print(show(argv[1]))
        return 0
    if len(argv) == 2 and argv[0] == "solved":
        check_state(argv[1])
        print(is_solved(argv[1]))
        return 0
    print(__doc__.split("Command line")[1].strip("-\n "), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
