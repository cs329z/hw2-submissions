# Prism Courier

Implement `/app/solver.py` with `plan(level: dict) -> list[str]`. The function must return a legal route that visits every signal checkpoint in order and then reaches the exit with the required signal. This is an original ARC-inspired planning task using the ARC game engine, not an official ARC-AGI-3 game or score.

Inputs are rectangular ASCII maps in `level["grid"]`, with coordinates `[x,y]` measured from the top-left. `level["initial_signal"]` and `level["exit_signal"]` are integers 0–7 encoding three bits. `level["checkpoints"]` is an ordered list of objects with `position: [x,y]` and `signal: int`. There is exactly one `S` and one `G`.

Rules:

* Actions are the strings `U`, `D`, `L`, `R`, moving one cell. Walls (`#`) and movement outside the grid block movement. Blocked actions still consume one action.
* `.` and `S` are ordinary floor. Entering `r`, `g`, or `b` toggles the signal with XOR 1, 2, or 4, respectively. Effects happen on entry, not while standing still.
* Entering `<` rotates the three-bit signal left: `((s << 1) & 7) | (s >> 2)`. Entering `>` rotates it right: `(s >> 1) | ((s & 1) << 2)`.
* Gates `a`, `c`, and `d` require the incoming signal to have bit 1, 2, or 4 set, respectively. An admitted gate does not change the signal. A rejected entry leaves both position and signal unchanged.
* Uppercase `P` and `Q`, when present, each occur exactly twice. Entering one teleports the courier to its partner in the same action. The destination does not immediately teleport back.
* After movement, any transformation, and any teleport, check ONLY the next required checkpoint. If both position and signal match, advance the checkpoint index by one. Passing a future checkpoint early has no effect. Visiting a checkpoint does not consume or change the signal.
* `G` is traversable at any time. Winning requires standing on `G`, completing all checkpoints, and matching `exit_signal`. Early visits do not end the game.
* A plan may revisit a coordinate with a different signal or checkpoint index. No reset actions are available within a plan.

All supplied levels are solvable, have dimensions 5–15 inclusive, at most four checkpoints, and a route within `level["max_actions"]` (at most 4096). Your route need not be shortest. Only `solver.py` is submitted. The standard library and the public `courier` module are available; avoid other external commands or files, and do not launch a program at import time. The verifier calls the function on new levels with the same rules and limits.

Explore `/app/courier.py`, `/app/samples.json`, and `/app/play.py`. Run `python /app/play.py --sample 0` to evaluate your current planner and show its final state; add `--trace` to inspect every transition. These are public development levels, not the complete evaluation set. The initial solver intentionally raises `NotImplementedError`.

Verification replays your returned actions in a clean authoritative engine. Every evaluation level must win within its stated action budget; malformed outputs, exceptions, illegal action names, or timeouts fail. Each call has a 10-second runtime limit. Print debugging to stderr if needed. Do not modify the game engine or public samples as your solution: only `/app/solver.py` is collected.
