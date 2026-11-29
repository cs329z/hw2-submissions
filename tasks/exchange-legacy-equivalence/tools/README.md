# Maintainer notes (not part of the image; the agent never sees this folder)

## This variant: legacy equivalence

The agent gets no rulebook. It gets `docs/INTERFACE.md` (formats only) and `/app/legacy_core`, the
INDEPENDENT implementation `tools/alt_model.py` (+ `tools/legacy_wrapper.py` for default-config loading),
compiled to bytecode during the image build (`environment/legacy_src/`; the
sources are deleted in the same build step and never reach the container's filesystem). The task is to
make `harborx` (reference + 100 deviations) behave exactly like `legacy_core`.

Independence guard in `tests/test_outputs.py`: before `harborx` is imported the verifier deletes
`/app/legacy_core` and `harborx/__pycache__`, requires `harborx` to contain source files only, and installs
an audit hook that refuses (a) `marshal` deserialization outside the import of a source file, (b) running
code objects compiled from the legacy core, (c) starting other programs. Tested against: a wrapper
importing `legacy_core`, bytecode copied into `harborx`, bytecode copied elsewhere and put on `sys.path`,
bytecode embedded and loaded with `marshal` + `exec`, and a subprocess wrapper - all score 0.

Why an independent implementation and not the reference itself: in a first version `legacy_core` was the
reference, i.e. `harborx` minus the deviations with the same structure. Gemini then diffed the bytecode of
same-named functions (`dis`) and found all 100 places mechanically. `alt_model` has a completely different
structure (one flat list, everything recomputed), so a structural diff says nothing; it agrees with the
reference on every scenario, every log and 5,000+ further random logs (`difftest.py`). It is slow on deep
books, so bench timing compares with `tests/ref_harborx` (the reference, hidden), as INTERFACE.md 6.2 says.


## What is where

| path | role |
|---|---|
| `solution/harborx/` | the conforming reference implementation (what the oracle installs) |
| `solution/tests/test_core.py` | the unit tests with the three wrong pins corrected |
| `tests/ref_harborx/` | **generated** copy of the reference; the verifier times it and compares bench events against it (rule 20) |
| `environment/app/harborx/` | **generated**: reference + all deviations (`make_buggy.py`) |
| `environment/app/tests/test_core.py` | **generated**: unit tests, three of which pin wrong behaviour (`make_shipped_tests.py`) |
| `environment/app/bench/` | two public bench sessions (150,000 commands, ~20,000 open orders), no expected results |
| `tests/bench/` | two hidden bench sessions of the same kind (other seeds) |
| `tests/scenarios.py` | hand-derived rule scenarios (expected events written from the rulebook) |
| `tests/fuzz_cases.json.gz` | **generated**: 600 random command logs with fail-overs and the reference outputs |
| `tools/alt_model.py` | independent second implementation: flat lists, everything recomputed (correct but slow) |

## Rebuild

```bash
python tools/build_all.py            # reference copy for the verifier, shipped package, shipped unit tests
python tools/build_all.py --cases    # ... and the 600 random logs (only if the reference or fuzz.py changed)
python tools/bench_gen.py OUT.jsonl.gz SEED     # a new bench session
```

## Evidence that the verifier is sound

```bash
python tools/difftest.py 2000 1      # reference == independent model, with and without fail-overs
python tools/make_buggy.py --list    # the 100 planted deviations (N01-N49 live in tools/more_bugs.py)
python tools/check_deviations.py     # reference passes; independent model passes (events); shipped fails;
                                     # reference + any single deviation fails (a scenario or logs)
python tools/near_miss.py            # 28 plausible wrong fixes that are not planted: all rejected;
                                     # 2 behaviourally equivalent formulations: accepted
python tools/perf_variants.py        # time of differently built engines on a bench session
python tools/check_bench.py          # rule 20 through the verifier: reference passes, shipped fails (events),
                                     # an alternative efficient design passes, the naive model is too slow
```

Last run (63 scenarios, 600 logs = 106,800 commands, 2 hidden bench sessions = 300,004 commands):

* reference 63/63, 600/600, bench 2/2 (1.0x); independent model 63/63 and 600/600 (too slow for the bench);
* Harbor oracle run: reward 1 in 48 s (63/63, 600/600, bench 2/2 at 0.9x and 1.1x);
* shipped code 2/63, 0/600, bench events differ from the first command on;
* each of the 100 single deviations fails: 86 fail at least one hand-derived scenario, 14 are caught only
  by the random logs;
* `near_miss.py`: all 28 wrong fixes rejected, both equivalent formulations accepted;
* bench timing on one session: reference 3.2 s, shipped 0.9x, no change stamps 1.2x, level totals summed
  1.4x, exposure summed per owner 2.3x, linear stop scan 3.6x, all four together 6.3x (bar: 12x + 5 s);
  exposure summed over all open orders 45x, FOK on a deep copy and sort-per-command > 47x (stopped).

## Design notes

* Reward is binary; `test-stdout.txt` and `/logs/verifier/details.json` list every failed scenario with its
  rule number and the first mismatching event list, plus the bench timings. The report's failure analysis
  is built from that.
* Expected outputs of a log are those of a run *without* fail-over (rule 19.2: a fail-over is invisible),
  so the snapshot layout is free.
* The throughput bar is relative to the reference timed on the same machine in the same verifier run, so it
  does not depend on the hardware. The oracle sits at 1x of a 12x bar.
* Events are compared as JSON values; nothing inspects source code.
* Deviation families: order entry (V, T), matching (M), auctions and phases (A, P), risk (R), fees and
  accounts (F, L), market data (D, S), cancels (C), snapshots (SN), derived state - totals, indexes, change
  stamps (K, and R1-R3, A3, D5, SN7). The derived-state ones are the long-horizon part: they corrupt a
  running total or an index at one moment and produce a wrong event much later.
* Latent chains: M6 hides R2 and K4 (the in-place reduction path is dead code until M6 is fixed); A8 hides A4.
