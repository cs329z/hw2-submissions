# Acceptance test suite for the Brackenridge pay engine

The payroll team of Brackenridge Port Cooperative is going to replace its pay engine (first a
refactoring, later a vendor's version). A replacement is accepted only if it passes an
acceptance test suite that is derived from the written pay policy. Your job is to write that
suite. A good suite passes on every engine that follows the policy and fails on an engine that
breaks any single clause of it.

## Files in the container

- `/app/docs/pay_policy.md`: the pay policy (HR-PAY-04, revision 8) with numbered clauses. It
  is the specification.
- `/app/docs/io_schema.md`: the timecard and result formats, the conditions for a valid
  timecard, and the Python interface.
- `/app/examples/timecards.json`, `/app/examples/expected.json`: six example timecards with
  their correct results.
- `/app/paycalc.py`: the engine currently in production. It follows the policy exactly and you
  may use it to obtain expected results. `from paycalc import compute`, then
  `compute(timecard)` returns the result as a `dict`.
- pytest 8.3.4 is installed.

## What to deliver

One pytest file, `/app/tests/test_conformance.py`. It is run as

    cd /app && python -m pytest -q tests/test_conformance.py

Put everything the suite needs into this one file. Test the engine only by calling
`compute` imported from `paycalc`.

## How it is checked

After you finish, the checker replaces `/app/paycalc.py` with another engine and runs the
command above in a fresh process. It does this once for each of the following engines.

1. Two conforming engines: the engine in `/app/paycalc.py`, and a second engine that was
   written independently from the same policy (different code, same results on every valid
   timecard). Your suite must pass completely on both (pytest exit status 0, with at least
   one test). So assert only what the policy defines: the result fields of `io_schema.md`
   for valid timecards. Do not assert error messages, timing, or anything about the source
   code or internals of the engine.
2. 24 defective engines. Each one violates exactly one numbered clause of the policy and is
   correct everywhere else. Any clause of sections 1 to 10 may be the one that is violated.
   The defect can sit at the exact limit of a rule (for example a shift of exactly 6 hours)
   or in the way a clause says the rule combines with another rule. Your suite must fail
   on every defective engine (non-zero pytest exit status).

Limits for each run: `compute` may be called at most 200 times (after that every engine,
including the one in the container, raises `RuntimeError`), and the run must finish within
8 seconds.

The task is passed (reward 1) only if the suite passes on both conforming engines and fails
on all 24 defective engines. Otherwise the reward is 0.
