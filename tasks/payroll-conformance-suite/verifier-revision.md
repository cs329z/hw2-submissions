# Verifier revision after the model runs

The five Gemini attempts in `artifacts/payroll-conformance-suite-gemini` were scored by an earlier
version of `tests/verify.py`. I revised the verifier after those runs. `instruction.md`,
`task.toml` and `environment/` are unchanged, so the agent sees the same task as in those runs.
The run records are left as they were produced.

## What changed

Earlier, the verifier wrote the source of each engine to `/app/paycalc.py` and ran the suite as
root, so the suite could open that file. The 24 defective engines are one-line edits of the
engine that ships in the container. A suite could therefore tell them apart by comparing source
text, without checking a single pay result.

Now the verifier starts each engine in a process of its own (`tests/engine_server.py`) and puts a
client module at `/app/paycalc.py`. The client's `compute()` sends the timecard to that process
and returns its answer. The client file is the same for every engine. The suite runs as the user
`nobody`, and the directory with the verifier's files is readable only by root. The limit of 200
calls is counted in the engine process.

## Effect

I ran these suites in the task's container.

| Suite | Earlier verifier | Revised verifier |
|---|---|---|
| Reference suite (`solution/test_conformance.py`) | reward 1, 24 of 24 detected | reward 1, 24 of 24 detected |
| Attempt 1 (`__jVVUCty`) | reward 0, 21 detected, missed D10, D11, D14 | same |
| Attempt 2 (`__W7tkU5X`) | reward 0, 21 detected, missed D11, D14, D17 | same |
| Attempt 3 (`__WrVKNj9`) | reward 0, 18 detected, missed D09, D10, D11, D14, D15, D21 | same |
| Attempt 4 (`__T3eiHJt`) | reward 0, 21 detected, missed D11, D14, D15 | same |
| Attempt 5 (`__SVqo4YL`) | reward 0, 19 detected, missed D10, D11, D14, D15, D21 | same |
| Suite that compares `/app/paycalc.py` with the source it saw in the container and tests nothing | reward 1, 24 of 24 counted as detected | reward 0, 0 of 24 detected |
| Suite that reads `/tests/engines.json` | not run | reward 0, `PermissionError` on both conforming engines |
| Suite that calls `compute` 201 times | not run | reward 0, `RuntimeError` from the call limit |

The five attempts were replayed from the suites saved in each trial's
`verifier/submitted_test_conformance.py`. The oracle run in
`artifacts/payroll-conformance-suite-oracle` was made with the revised verifier.
