# MiniEngine incident replay

On a mixed request workload, some streams diverge from ordinary greedy decode
after a speculative rejection. Other replays stall or lose KV capacity under
pressure. Reproduce the incident and repair the serving engine.

```sh
cd /app
python replay.py workloads/incident.json --expect workloads/incident.expected.json
```

The capture contains one failing workload and its known-good token streams.
The replay emits JSON events with a scheduler tick, request ID, and a token or
finish reason. You can inspect the engine, add instrumentation, and build your
own replays. The grader uses different prompts, arrivals, page sizes, model
seeds, and draft behavior through the same interface.

The repaired engine must meet these serving requirements:

- Each request streams the same tokens in order as independent greedy decode
  on the same target. Stop at the request's token limit, its first configured
  stop token, or cancellation. Emit one finish event and release the request's
  resources. A cancelled request emits no tokens at or after cancellation.
- Mixed requests must finish under the configured page budget when each
  request fits individually. Keep chunked prefill, continuous batching, prefix
  reuse, and speculative verification working on workloads that exercise them.
  When the draft agrees, a target verification forward must be able to commit
  more than one token. The grader counts actual target forwards.
- While requests run, their committed target and draft histories must agree
  with ordinary decode on their respective models.
  Tentative drafts may use scratch space during verification, but rejected
  drafts must not consume committed KV or leave whole unused pages reserved
  after a step. At each tick boundary request page tables cover just the
  committed history. Shared prefixes must stay valid when another request
  finishes or is cancelled. At idle every usable page belongs to the cache
  or is free.
- Keep the existing replay and engine interfaces. Both `paged` and `batched`
  (dense KV) replay modes use deterministic tiny CPU models. No downloads,
  external service, or GPU are needed.

Submit repairs under `/app/miniengine/`.
