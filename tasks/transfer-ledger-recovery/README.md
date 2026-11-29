# Transfer ledger recovery

This task measures whether a coding agent can preserve data integrity while
repairing an event-driven service. Deposits and transfers can arrive out of
order, be redelivered, or be processed by concurrent workers. A correct repair
must combine sequence dependencies, durable deduplication, and transactions.

## Agent-visible starting point

The Docker image contains a small Python package, CONTRACT.md, INCIDENTS.md,
and one smoke test. The starter passes that smoke test but uses volatile
balances, does not retain pending event payloads, and lacks transactional event
deduplication. The private tests and oracle are not copied into the image.
The image is pinned by digest and needs no external services. Only the model
agent installation needs network access; verification uses the standard library.

## Acceptance checks

| Checks | Requirement |
|---|---|
| 1–6 | Deposits, two-account transfers, sequence gaps, fixed-point replay, insufficient funds, dependency cycles |
| 7–11 | Event and slot uniqueness, canonical batch retries, durable empty receipts |
| 12–13 | Input validation and rollback of every effect of a failed batch |
| 14–17 | Restart recovery, fresh reads, detached snapshots, exact names, integer arithmetic |
| 18 | Eight generated histories, each with 70 events delivered in shuffled batches |
| 19–22 | Independent processes, concurrent fresh construction, duplicate/conflicting writers, brief SQLite contention |
| 23–24 | Process interruption and readers seeing whole committed batches |

The binary reward is 1 only when all 24 test methods pass. Verifier logs retain
individual failures and checks.json. Tests exercise the public API and do not
require the oracle's schema or source code. The interruption check accepts
both legal outcomes (before or after commit); it rejects partial results,
without assuming an exact scheduler interleaving.

## Reference solution and verifier audit

The oracle stores a durable event journal and batch receipts in SQLite, serializes
writers with BEGIN IMMEDIATE, and computes state through deterministic replay.
A separate dependency-graph replay implementation passes the same tests.
The starter and mutations that ignore ordering, permit overdrafts, mishandle
batch identity, or commit partial batches are rejected. Audit scripts and
outputs are in writeup/4_create_tasks/validation/.

Reproduce the oracle:

```bash
uv run harbor run --path tasks/transfer-ledger-recovery --agent oracle \
  --n-attempts 1 --n-concurrent 1 --job-name transfer-ledger-recovery-oracle \
  --jobs-dir tasks/transfer-ledger-recovery/artifacts --yes
```

Run the five model attempts as one job:

```bash
uv run harbor run --path tasks/transfer-ledger-recovery \
  --agent-import-path pinned_agent:MiniSweAgent \
  --model openrouter/google/gemini-3.8-flash --env-file .env \
  --n-attempts 5 --n-concurrent 1 --job-name transfer-ledger-recovery-gemini \
  --jobs-dir tasks/transfer-ledger-recovery/artifacts --yes
```

Use a new job name if those results already exist. The submitted artifacts are
retained unchanged. The task has a 15-minute agent limit and a 3-minute verifier
limit. Full replay is allowed; high-throughput performance is not graded.
