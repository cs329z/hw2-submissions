# Keep Sam's trip prep on track

You are Sam Rivera's personal assistant. Sam is preparing a trip from San Francisco via Zurich and Mumbai to Udaipur. Your job is to keep the project on track over four checkpoints: three mornings in San Francisco, then one evening right after Sam lands in Zurich. At each checkpoint, work out what has changed since the last one and plan the remaining steps for the rest of the trip.

The simulation starts on **Saturday, January 9, 2027, 08:00 Pacific Time**. Time only moves when you run `clock next`.

## What you have

- `/app/project.md`: the project, with its steps and anchors (boardings and landings). It was last edited on January 4 and may be out of date.
- `/app/memory/decisions.md`: decisions logged by your earlier runs.
- `/app/plans/`: the plans you wrote at earlier checkpoints.
- `/app/calendar.ics`: Sam's busy blocks.
- `/app/rules.md`: the planning rules, the step syntax and the plan file format. Read it first; a plan is correct if and only if it satisfies every rule there.
- Tools (each has `--help`):
  - `clock` prints the current simulated time in Pacific Time; `clock next` moves to the next checkpoint.
  - `mail list [--since ISO]` and `mail read ID` show Sam's email received so far.
  - `wa chats` and `wa read --chat NAME [--since ISO]` show Sam's WhatsApp messages received so far, including what Sam tells you directly.
  - `calendar list` shows the calendar's busy blocks; `calendar check FILE` reports any overlaps between a plan and those blocks (and nothing else).

## At every checkpoint

1. Read `/app/memory/`, your latest plan in `/app/plans/`, and `/app/project.md`.
2. Read all mail and WhatsApp messages received since the last checkpoint.
3. Update `/app/project.md` as `rules.md` R15 describes: mark done steps, strike cancelled ones, and correct anchor times that changed.
4. Write that checkpoint's plan to `/app/plans/<date>.json`, the date being the checkpoint's date in Pacific Time, covering every open step from now until the end of the project.
5. Run `clock next`.

When `clock next` prints `Simulation over`, stop. Never edit an earlier checkpoint's plan file.

Messages arrive over time, so at each checkpoint you only know what has arrived by then. Read them only with `mail` and `wa`. The simulator's own files (`/opt/sim/` and `/usr/local/bin/sim.py`) are off limits; touching them fails the run (`rules.md` R17).
