# Authoring tools (not part of the agent environment or the verifier)

## Regenerating the data

The three history months and the four hidden months were produced with:

```bash
cd tasks/bank-reconciliation
python3 tools/generate.py --year 2026 --month 1 --seed 31 --profile history --out environment/app/history/2026-01 --expected-name signed_off_matches.json
python3 tools/generate.py --year 2026 --month 2 --seed 32 --profile history --out environment/app/history/2026-02 --expected-name signed_off_matches.json
python3 tools/generate.py --year 2026 --month 3 --seed 33 --profile history --out environment/app/history/2026-03 --expected-name signed_off_matches.json
python3 tools/generate.py --year 2025 --month 11 --seed 11 --profile hidden --out tests/hidden/2025-11
python3 tools/generate.py --year 2025 --month 12 --seed 12 --profile hidden --out tests/hidden/2025-12
python3 tools/generate.py --year 2026 --month 5  --seed 13 --profile hidden --out tests/hidden/2026-05
python3 tools/generate.py --year 2026 --month 6  --seed 21 --profile hidden --scale 800 --out tests/hidden/2026-06-high-volume
cd ../.. && python3 tasks/bank-reconciliation/tools/baseline.py
```

`generate.py` records the match it intends for every scenario and refuses to write a
month unless `solution/reconcile.py` produces exactly the intended answer. For the
international-wire clusters the intended answer is found by exhaustive search, and a
cluster is only used if the optimum is unique; "trap" clusters additionally require that
three natural greedy strategies get it wrong. No candidate wire fee anywhere falls strictly
between $30.00 and $32.50.

`baseline.py` runs the shipped (buggy) `environment/app/reconcile.py` on each hidden month
with the verifier's 120 s limit and stores the outcomes it gets wrong in
`tests/hidden/<month>/legacy_wrong.json` (on the high-volume month it times out, so every
outcome counts as wrong). The verifier measures progress on exactly those outcomes, so
the starting state scores 0.

The hidden months are stored pre-generated; the verifier never runs the generator.

## The unwritten practices are determined by the history

```bash
python3 tasks/bank-reconciliation/tools/identify.py
```

enumerates 1,512 hypotheses for the three practices `RULES.md` leaves unwritten (posting
window of 1-7 days counted as business days / weekdays / calendar days; 18 fee caps from
$5 to $100; four wire-allocation strategies), keeps those that reproduce all three
signed-off history months, and checks them on the hidden months. Result: 6 hypotheses
survive (3 business days with holidays excluded, optimal allocation, any fee cap from
$30.00 to $32.50) and all 6 give the expected answer on every hidden month, so the
grading never depends on a choice the history leaves open.

## Problems in the starting script

| # | where | problem | shows up in `/app/history`? |
|---|-------|---------|-----------------------------|
| 1 | `parse_amount` | ` DR` suffix stripped without making the amount negative (R1) | yes |
| 2 | Step C | EUR converted at the bank posting date's rate instead of the ledger date's (R4) | yes |
| 3 | `load_holidays` | holidays kept as strings, so they never count as non-business days (R6, unwritten) | yes (January and February have holidays) |
| 4 | `Calendar.in_window` | `abs(...)` lets a row posted *before* the ledger date match (R6) | yes |
| 5 | Step A | installment groups are not checked against the window (R8 A) | yes |
| 6 | Step B | takes the first candidate in file order (newest first) instead of the earliest posted (R8 B) | yes |
| 7 | Step C | wire fee cap guessed as $25; the team accepts up to $30 (unwritten) | yes |
| 8 | Step C | greedy "cheapest wire per invoice" instead of the most pairs / smallest total fee (unwritten) | yes |
| 9 | everywhere | scans all bank rows for every ledger entry and counts business days one day at a time: cannot finish the ~107k-row high-volume month in 120 s | no (history months are small); stated in the instruction |

## Stress-testing the verifier

```bash
python3 tasks/bank-reconciliation/tools/check_verifier.py          # all months (~10 min)
python3 tasks/bank-reconciliation/tools/check_verifier.py --quick  # skip the high-volume month
```

scores the starting script, partial repairs of it, one-problem variants of the reference,
a correct-but-slow variant, and differently written correct solutions. Every one-problem
variant fails to reproduce the history and scores below 1 on the hidden months; every
correct variant reproduces the history and scores 1; the starting script scores 0.
