# Recover a walker's goals from the way it sets off

We model how a person steers through an open space as attraction to several goals at once (a behavioural-dynamics model of navigation). Your job is the inverse problem: work out what a simulated walker wants, purely from the directions it sets off in.

## The walker
The arena is the unit square. A walker has K hidden goals at positions g_k with desires w_k > 0, and a hidden distance exponent p. Placed at a start point s, it feels a pull from every goal,

    pull_k = w_k * (g_k - s) / |g_k - s|^(p + 1)      (strength w_k / distance^p, pointing at the goal)

and sets off in the direction of the sum of all pulls. `heading(x, y)` in /app/walker.py returns that direction in degrees counter-clockwise from the +x axis, in (-180, 180], as logged by a tracker that rounds to 0.01 degrees. It returns 0.0 exactly at a goal. Each call is one trial; a walker allows at most 40,000 trials per run, and start points must lie inside the arena.

Every walker satisfies:
- 3 <= K <= 10, and 1 <= p <= 3.
- All goals lie in [0.1, 0.9] x [0.1, 0.9], and any two goals are at least 0.1 apart.
- Desires are scaled so the largest is exactly 1; the smallest can be as low as 0.002.
- Within distance 0.002 of a goal, the heading is within 30 degrees of the straight direction to that goal. Nothing is promised about how far a weak goal's influence is visible beyond that.

## What to deliver
Write /app/recover.py. Run as `python recover.py` from /app, it must use only `from walker import heading` to study the walker and write /app/recovered.json:

    {"p": 2.0, "goals": [{"x": 0.31, "y": 0.72, "desire": 1.0}, ...]}

with every goal listed once, in any order, and desires scaled so the largest is 1.

/app/walker_params.json holds the true parameters of the example walker so that you can check your program. It is one easy instance. We will run your program on six other walkers that span the full ranges above, including walkers with many goals and with desires close to the minimum; for those runs walker.py is replaced and walker_params.json does not exist. Each run has 120 seconds. numpy and scipy are installed.

A walker counts as recovered if the number of goals is right, every position is within 0.0002, every desire is within 0.5% of its true value, and p is within 0.005. The headings are precise enough to do much better than this. The task is passed only if all six walkers are recovered.
