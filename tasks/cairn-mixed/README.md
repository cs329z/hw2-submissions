# Cairn Mixed: final five-attempt evaluation

A selected task that tests optimization across input families and compound cache
failures. Earlier tasks and their artifacts are preserved under
`experiments/task-drafts/` at the repository root.

**Final result: 0/5 successes.** All five fresh Gemini 3.8 Flash attempts submitted
within their time limits with no Harbor exceptions. All 100 seeded scale checks
passed; documented functional behavior caused every failure. The closest attempt
passed 36 of 37 verifier groups but ignored a detectable same-length journal
checksum edit. The task inputs match the frozen source hashes before and after
the batch. No grader changes were made after the qualifying pilot.

| Trial suffix | Reward | Agent time | Failed functional groups |
|---|---:|---:|---:|
| 4qCAzxm | 0 | 16:10 | 10 |
| 9PwH7Cw | 0 | 18:48 | 3 |
| 9wTjzxD | 0 | 14:50 | 1 |
| P79ZkoC | 0 | 14:46 | 3 |
| YNo846A | 0 | 18:48 | 4 |

The three-container job finished in 38m37s. Recorded response-level provider
charges sum to $5.944; Harbor's top-level cost field is zero. Raw results are in
`artifacts/cairn-mixed-gemini/`, and the per-trial review with failure methods,
interpretations and cost derivation is `validation/five_attempt_review.json`.
The one-page submission report is `report.pdf` (source: `report.tex`). These five
trials meet the local target, but do not guarantee the staff rerun's success rate.

**Pilot status:** one fresh Gemini pilot submitted a solution and received reward
0, with no harness error or agent timeout. All 20 scale checks passed; three
functional groups failed. Two minimal reproductions confirm a missed historical
range conflict after compaction and ignored corruption after a detectable
same-length WAL edit. The oracle rejects both cases correctly. Review evidence
is in `validation/pilot_review.json`. It qualified the task for the separate
five-attempt batch reported above. Task inputs remain frozen.

The unchanged starter is correct on the functional contract. The task remains
optimizing an embedded transactional store while preserving its API and disk
format. The grader now checks a broader set of valid call combinations, including
cases outside the previous successful implementations' efficient paths.

## New workload families

| Workload | What it exercises | Process CPU cap |
|---|---|---:|
| straddled_ranges | 4,096 old writing transactions and 32,768 intervening two-key commits; changed-key envelopes overlap each unchanged read range | 20 s |
| sparse_visibility | 65,536 retained keys, initially 16 live values; limited scans with deletes, resurrection, pinned snapshots and compaction | 15 s |
| buffered_scans | Limited ordered scans that merge a buffered deletion, modification and insertion into a 65,536-key snapshot | 15 s |

The previous seven scale workloads remain. Exact budgets, input families,
measurement definitions and cache-coherence rules are public in `SCALE.md`, with
full reproducing code in `bench.py`. String prefixes vary, including Unicode and
NUL. All ten families have two independently seeded workers in the verifier.

Correctness checks include 12,000 generated operations checked against a separate
in-memory transaction model, plus disk compatibility, repeated corruption errors,
operator repair, manifest replacement with preserved mtime/size, concurrent
processes and the specified crash boundaries. The full verifier has **37 groups**:
27 functional and ten scale groups. Every group must pass for reward 1.

The optimized oracle now also indexes live visibility without dropping durable
tombstones. A persistent treap alternative is checked to ensure the grader accepts
an index design other than the oracle's AVL tree. No implementation or source
pattern is prescribed.

## Conservative pre-pilot gate

`python3 tasks/cairn-mixed/validate.py` writes actual logs and checks all of these:

1. The full verifier accepts both the oracle and a different treap implementation.
2. The correct starter passes correctness/public tests and fails the resource task.
3. Plausible partial optimizations pass correctness but fail targeted resource cases.
4. Two COMPLETE saved passing model solutions are re-evaluated as local fixtures.
   Each must fail at least two of the three new workload families.
5. Both correct implementations must have at least **3x process-CPU headroom** on
   every seeded instance of the three new families.

The historical solutions are stored in `validation/fixtures/` with provenance.
They are outside the Docker agent environment. Their local failures on a new task
are **not fresh model failures**, and do not change their old 1.0 rewards.

`validation/preflight.json` records whether the gate passed and hashes the source
files. This establishes local grader behavior, not that Gemini will fail. A new
model may still construct a better solution. The local non-Linux read meter is an
explicitly labeled development proxy; actual grading uses Linux rchar.

## Run one pilot

From the normal terminal in the repository:

```bash
bash scripts/run_cairn_pilot.sh cairn-mixed
```

The script first checks that the conservative local gate is satisfied and still
matches the source. It then runs the real Docker oracle. Only if that oracle gets
reward 1 AND maintains 3x CPU headroom on the new families will it spend on exactly
one Gemini 3.8 Flash pilot. It stops before the model if any prerequisite fails.

The screening rule is explicit: a successful pilot disqualifies the candidate
from the five-run queue. A failed pilot needs trajectory/verifier inspection to
establish a genuine implementation failure before a five-attempt job. Refusals,
setup errors and unfinished agent work do not meet that condition. The script
never starts five attempts automatically and does not upload/share results.

The pilot was followed by the five required independent attempts together. The
report uses that fresh batch; the separate pilot is not counted toward 0/5.

## Five fresh attempts in parallel

The final batch is complete. The command used from the normal terminal was:

```bash
bash scripts/run_cairn_five.sh
```

This creates one five-attempt job, running three independent containers at a time.
Three-way concurrency gives two waves. At the pilot's duration, expect roughly
30–40 minutes plus variability; if every agent consumes its full allowance,
allow around 60–70 minutes including normal setup and verification. This is an
estimate, not a deadline guarantee. The script checks for at least three Docker
CPUs and 5.5 GiB of Docker memory before starting, preserves the evaluation's
original resource settings, and refuses to overwrite an existing final job.

Pass a concurrency argument if needed, e.g. `bash scripts/run_cairn_five.sh 2`.
Two-way concurrency has three waves and may exceed 90 minutes if every agent
uses the full allowance. The five-way option requires at least five Docker CPUs
and 8.5 GiB memory. The task, model, agent, timeouts and grading remain identical;
only the number of simultaneously running independent trials changes.

All five results are retained in `artifacts/cairn-mixed-gemini/`, with a concise
`five_attempt_summary.json`. The pilot is separate. The script does not upload
results, alter the task, stop early after unfavorable outcomes, or start another
job. Keep the task frozen while these attempts run.
