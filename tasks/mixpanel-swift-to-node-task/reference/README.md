# Reference fixtures and verifier validation

This folder is never copied into the agent's container. It records how the hidden expected outputs in `tests/fixtures/expected.json` were produced and how the verifier was validated.

## Upstream SDK

- Repository: https://github.com/mixpanel/mixpanel-swift
- Release tag `6.8.0`, annotated tag object `60fbcac3003790b6a655b4ee1233450fb19e22bb`, commit `3ca6df40d42864843c02f218d378c2bfb8111407`
- The unmodified source is in `environment/mixpanel-source/`. The agent reads it there, and the Swift harness builds that same copy.

## How the expected outputs were produced

1. `generate_cases.py` writes 290 seeded test inputs (seed 329) to `tests/fixtures/cases.json`, plus the three public examples. A case is a list of operations, an optional list of scripted server responses, and an optional backup host. The script generates inputs only and never predicts outputs.
2. `swift-harness/` is a SwiftPM executable that links the real SDK. For each case it creates a fresh instance and runs the operations. After every call it waits for the SDK's `trackingQueue` and `networkQueue` to go idle. A `URLProtocol` registered on `URLSession.shared`, which the SDK's `Network` layer uses, records every request to the primary or backup host and answers it with the case's next scripted response (status, body, and optional `Retry-After`), or fails it with `URLError(.notConnectedToInternet)`. Unscripted requests get HTTP 200 with body `1`. A `restart` operation removes the instance and calls `Mixpanel.initialize` again with the same options, so the new instance reloads the SDK's own `UserDefaults` and SQLite state. The SDK configuration is listed in `instruction.md`.
3. `normalize_raw.js` normalizes the raw captures with the same `normalize.js` the grader uses, then writes `tests/fixtures/expected.json` and `environment/app/examples/*.expected.json`.
4. The Swift run is done twice. `generate_fixtures.sh` fails unless both runs normalize to identical output.

Reproduce with `bash tasks/mixpanel-swift-to-node-task/reference/generate_fixtures.sh`. This needs macOS with Swift 5.9+ and Docker; grading does not need Swift. The SDK's persistence (SQLite, `UserDefaults`) and networking use Apple Foundation, which is why fixtures are generated on macOS and stored. `raw/` holds the unnormalized Swift captures.

Grading excludes values that are platform-specific or random: automatic platform properties, timestamps, random event and session IDs, generated device UUIDs, and the SQLite row `id` that the SDK attaches to each sent record. `instruction.md` lists the exact normalization.

Time-dependent behavior is kept deterministic. `Retry-After` values in the cases are either non-positive, unparseable, or 3600 seconds, and the SDK's backoff after two consecutive failures is at least 60 seconds. Every case finishes in a few seconds, so whether a later flush is blocked never depends on machine speed.

## Verifier validation

`verifier_selftest.py` grades the oracle, the starting stub, a no-op implementation, and 21 mutants of the oracle, each with one plausible porting mistake. The mistakes cover tracking, identity, response classification, backup-host failover, `Retry-After` and backoff, persistence across restarts, and opt-out. The latest output is in `verifier_selftest_output.txt`:

- The oracle scores 1.0.
- The stub and the no-op score 0.
- Every mutant scores below 1.0 (0.575 to 0.991).

A correct port of the v1 subset of this task (no failures, persistence, or opt-out), with the request `host` added, scores 0.520.

`alt_impl/mixpanel_rowstore.js` is a structurally different correct port of the v1 subset (no failures, restarts, or opt-out). It scored 1.0 on the v1 fixtures and is kept for reference.

Cases whose operations send nothing on their own end with a sentinel `track` + `flush`, so a no-op cannot pass them.
