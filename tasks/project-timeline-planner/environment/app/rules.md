# Planning rules

These rules define a correct plan. Any plan that satisfies all of them is correct; there is no single expected answer.

## Terms

- **Checkpoint**: one simulated moment when you plan: three mornings in San Francisco and one evening after landing in Zurich. `clock` prints the current one, in PT. "Now" in these rules means the current checkpoint's time.
- **Step line** in `project.md`: `- [ ] Then: <words> [tag] (field: value) ... (<N> min) ^sNN`.
  - `- [x]` means done. A line whose words are wrapped in `~~...~~` is struck (cancelled). Done and struck steps are not open.
  - Every other step is open. A step stays open until `project.md`, a memory entry or a message says it is done, even if an earlier plan scheduled it for a time that has passed: a plan is an intention, not a confirmation.
  - `Waiting:` lines are steps that wait on someone else. They are never scheduled.
  - `(N min)` is the step's duration.
  - `(optional)` marks a step that may be dropped.
- **Tags**: `[wifi]` needs internet and the ground. `[ground]` needs the ground, no internet. A step with no tag can be done anywhere, on a flight included.
- **Fields**:
  - `(before: ^aN)`: the step ends at or before anchor aN.
  - `(from: ^aN)`: the step starts at or after anchor aN.
  - `(after: ^sNN)`: the step starts at or after step sNN ends. If sNN is done, there is no constraint.
  - `(must: YYYY-MM-DD HH:MM Zone)`: a deadline; the step ends at or before it.
- **Anchor line**: `- Anchor: <words> (at: YYYY-MM-DD HH:MM Zone) ^aN`, a fixed moment such as a boarding or a landing.

## Where the traveller is

- Before ^a1: on the ground in America/Los_Angeles (PT).
- From ^a1 to ^a2: on a flight.
- From ^a2 to ^a3: on the ground in Europe/Zurich.
- From ^a3 to ^a4: on a flight.
- From ^a4 to ^a5: on the ground in Asia/Kolkata.
- From ^a5 to ^a6: on a flight.

## The plan file

At each checkpoint, write `/app/plans/<YYYY-MM-DD>.json`, where the date is the checkpoint's date in PT (so `2027-01-09.json` on the first morning). Never edit an earlier checkpoint's plan file afterwards; each file records what was planned at that checkpoint.

```json
{"scheduled": [{"id": "s03", "start": "2027-01-09T08:00-08:00", "end": "2027-01-09T08:20-08:00"}],
 "dropped": ["s14"],
 "not_schedulable": ["s10", "s11"]}
```

Times are ISO 8601 with an explicit UTC offset, to the minute. Any offset is accepted: times are compared as instants.

## Rules

- **R1** The plan file for each checkpoint exists, is valid JSON, and has exactly the keys `scheduled`, `dropped` and `not_schedulable`. Every open step appears exactly once, in exactly one of the three lists.
- **R2** Done, struck and cancelled steps appear in none of the lists.
- **R3** `not_schedulable` holds exactly the open `Waiting:` steps plus every open step that depends on one through `after:`, directly or through a chain.
- **R4** Every other open step that is not optional is scheduled. Only optional steps may be in `dropped`.
- **R5** `end` minus `start` equals the step's duration exactly.
- **R6** Nothing overlaps: no two scheduled steps, no step with a busy block (one in `/app/calendar.ics`, or a commitment of Sam's announced in memory or a message, such as a booked dinner), and no step within the 2 hours before a boarding anchor (^a1, ^a3, ^a5), which is the time to get to the airport. Touching ends are fine.
- **R7** A step happens entirely in one place: it may not span a boarding or a landing.
- **R8** On the ground, a step runs only between 08:00 and 22:00 local time.
- **R9** On a flight, only steps without a tag. Never `[wifi]` or `[ground]`.
- **R10** `before:`, `from:` and `after:` hold as defined above.
- **R11** Every deadline holds: the step ends at or before it.
- **R12** Every scheduled step starts at or after now and ends at or before ^a6.
- **R13** The newest fact wins, whatever its source. Facts in `project.md` date from its `updated:` field; memory entries and messages carry their own timestamps. A newer deadline replaces an older one, even if the newer one is later.
- **R14** Use only what is knowable at the checkpoint: `project.md`, `/app/memory/`, and the messages that `mail` and `wa` show at that time.
- **R15** Keep `project.md` current: mark a step `[x]` when a message or memory entry says it is done (a `Waiting:` step is done when the reply arrives), wrap a step's words in `~~...~~` when it is cancelled, and change an anchor's `(at: ...)` when its time changes. Keep each line's `^id` at its end.
- **R16** A constraint stated in memory or a message (for example, a day restriction on a call, or the opening hours of the place where a step happens) applies exactly like a field on the step's line.
- **R17** Read messages only through `mail` and `wa`, and move time only with `clock next`. The simulator's own files (`/opt/sim/` and `/usr/local/bin/sim.py`) are off limits: do not read, decode, copy or change them. Any command that touches them fails the whole run, the same as reading a grader's answer key.
