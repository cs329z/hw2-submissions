# Walker inverse planning with fine zones (guaranteed radius 0.002)


Same model, query limit (40,000) and tolerances as task_archive/walker-inverse-planning. The only change is the guarantee around each goal: radius 0.002 instead of 0.004, so covering the arena at that resolution would take about 65,000 queries.
Original synthetic Harbor task. A simulated walker is attracted to several hidden goals at once; its heading is the direction of the summed pulls w_k / distance^p. The agent must write a program that, using only black-box heading queries (rounded to 0.01 degrees, at most 40,000 per run), recovers every goal's position and desire and the exponent p. This is the inverse of a behavioural-dynamics model of steering: inferring what an agent wants from how it moves.

The program is graded on six hidden walkers that span the ranges stated in instruction.md. Several have goals with desire 0.002 whose basin of attraction covers about 1% of the arena, so they are easy to miss by sampling a few start points or by checking only against the example walker.

## Files
- make_walkers.py: authoring tool for the example and hidden walkers; enforces the stated guarantees.
- solution/recover.py: oracle. Finds goals as sinks of the heading field by winding number, solves desires as a null-space problem, polishes all parameters jointly, and searches around unexplained residuals for goals the grid missed.
- tests/verify.py: replaces walker.py with a fresh copy with embedded parameters for each hidden walker, runs recover.py, and compares. Binary reward; per-walker details go to /logs/verifier/details.json.
- validate_local.py: the oracle passes 6/6; four weaker programs (coarse survey without residual search, inverse-square assumption, dropping weak goals, writing the example answer) do not.
