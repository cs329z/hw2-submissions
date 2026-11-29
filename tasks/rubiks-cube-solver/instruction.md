`/app/scrambles.txt` contains ten scrambled 4x4x4 Rubik's cubes. Each line is one scrambled cube's state.

A reference simulator is provided in `/app/cube4.py`. Its docstring defines the 96-character state format,
the 36 moves, and the conditions when a cube is solved.

Write `/app/solutions.txt` with ten lines. Line _i_ must be a space-separated sequence of the moves that
solve the cube on line _i_ of `/app/scrambles.txt`.

Each solution should be at most 300 moves. A cube solved in more than 300 moves earns partial credit,
falling linearly from 1 at 300 moves to zero at 600 moves.

Write the solver yourself. Do not install any packages, download existing solver code, or use online solvers.
Do not modify `/app/cube4.py` or `/app/scrambles.txt`.
