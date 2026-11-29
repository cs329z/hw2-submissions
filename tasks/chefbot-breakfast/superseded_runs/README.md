# Superseded runs

`chefbot-breakfast-gemini-v1/`: the first 5-attempt Gemini 3.8 Flash job (0/5 rewards; hidden scenarios passed
7, 3, 2, 7, 2 of 8). After it, replaying the attempts showed a verifier defect: a "someone moves the plate"
disturbance could put the plate on a counter with no free spot, giving it no position, so it could not be seen
(attempt `QUMTGC4`, scenarios 2 and 6). Under the fix (the person uses the nearest counter / sink with room)
that attempt fails the same scenarios anyway, so no outcome changed; the task was still fixed and all five
attempts re-run on the final version (`artifacts/chefbot-breakfast-gemini/`). These are kept, not hidden.
