# MiniEngine CPU replay

This tree adapts the student's CS349D MiniEngine snapshot based on
`stanford-mast/CS349D-miniengine` at `0d093a426c3ff3d6f094f8fcb07c2da846de92cf`.
It uses the engine's real request queues, target and draft forwards, radix
cache, and page allocator. A PyTorch CPU implementation serves the paged
attention kernel boundary. The replay drives scheduler ticks synchronously
instead of starting the HTTP server or background thread.

```sh
python replay.py workloads/incident.json --expect workloads/incident.expected.json
```

The original failing output and diagnostic are in
`workloads/incident.observed.jsonl` and `workloads/incident.error.txt`.

Workloads set the `seed` for target weights and may set `draft_seed` or
`draft_flip_modulus` for reproducible draft disagreements. They also set
`mode` (`paged` or `batched`), `page_size`, `pool_pages` (including the scratch
page), `chunk_size`, `max_running`, `lookahead`, and optional `stop_tokens`.
Each event has a `tick` and `id`. A submission has `prompt` and
`max_new_tokens`. Cancellation uses `"type": "cancel"` for an existing ID.

Use small nonempty prompts and positive generation limits. For paged tests,
each request's prompt and maximum output fit in the usable pool by itself.
