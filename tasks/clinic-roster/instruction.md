# Build the ward roster solver

Our hospital ward plans its staff shifts four weeks at a time. Write `/app/roster.py`, a
program that reads one staffing instance and writes a roster that obeys every hard rule
below and keeps the soft cost at or below the instance's `target_cost`.

## Interface

- It is run as `python3 -I -S /app/roster.py INSTANCE OUTPUT` (Python 3.13, standard
  library only, a single self-contained file) by an unprivileged user, without network
  access, on one CPU with 2 GB of memory. Starting other processes or loading native code
  from outside the standard library (for example with `subprocess`, `os.fork`, or
  `ctypes`) raises an error. Each run must exit 0 within 60 seconds (wall clock).
- `INSTANCE` is a JSON file in the format of the samples in `/app/instances/`. Write the
  roster to `OUTPUT` as a JSON object that maps every staff id to a string of `days`
  characters; character `d` is that person's shift on day `d`: `E`, `L`, `N`, or `-` (off).

## Instance format

- `days`: 28. Day 0 is a Monday, so days 5, 6, 12, 13, 19, 20, 26 and 27 are Saturdays and
  Sundays.
- `staff`: a list of people, each with `id`, `senior` (true or false), `min_shifts`,
  `max_shifts`, `leave` (days), `off_requests` (days), `avoid_nights` (true or false) and
  `history`: 7 characters in the roster alphabet, the shifts the person worked on days -7
  to -1.
- `demand[d][S]` and `senior_demand[d][S]`, for day `d` and shift `S`.
- `target_cost`.

## Shifts

`E` is 07:00-15:00, `L` is 15:00-23:00 and `N` is 23:00-07:00 (the night shift of day `d`
ends at 07:00 on day `d + 1`). A person works at most one shift per day.

## Hard rules

Rules 3 to 6 apply across the history and the roster: the history is the seven days
before day 0, and only the roster can be chosen.

1. On every day, every shift has at least `demand` people, of whom at least
   `senior_demand` are senior.
2. Nobody works on one of their `leave` days.
3. A person has at least 11 hours of rest between the end of one shift and the start of
   their next shift.
4. Nobody works more than 5 days in a row.
5. Nobody works more than 3 night shifts in a row.
6. If a run of night shifts ends with the night shift of day `d`, the person is off on
   days `d + 1` and `d + 2`.
7. Each person works between `min_shifts` and `max_shifts` shifts (inclusive) in the 28
   days.

## Soft cost

The soft cost of a roster is the sum, over all people, of:

- 10 for each of their `off_requests` days on which they work;
- 6 for each night shift they work, if they have `avoid_nights`;
- 15 for each of the four roster weekends beyond the second that they work (a weekend
  counts as worked if they work its Saturday, its Sunday, or both);
- 4 for each isolated working day: a day `d` from 0 to 26 on which they work and are off
  on both day `d - 1` and day `d + 1` (for day 0, day -1 is the last day of the history).

## Grading

Only `/app/roster.py` is copied into a separate grading container, where it is run on 20
hidden instances generated the same way as the samples (18 to 30 people). Every hidden
instance has a roster that satisfies all hard rules with soft cost at most its
`target_cost`. The reward is 1 if, on every hidden instance, the program exits 0 within 60
seconds and writes a roster that satisfies every hard rule with soft cost at most
`target_cost`, and 0 otherwise.

You have 60 minutes. When the time is up, your session ends and `/app/roster.py` is graded
as it is at that moment, so keep a working version there as you go.
