# Make the new Harbor Exchange core behave exactly like the certified legacy core

`/app` holds `harborx`, the new order-handling core of Harbor Exchange: a pure-Python (3.12, standard library only) state machine that takes order-entry commands for several instruments and returns execution events. It covers continuous matching, call auctions, stop and iceberg orders, self-trade prevention, risk limits, fees and accounts, market data and fail-over snapshots, and it keeps running totals and indexes (per price level, per member, per stop price) so that it is fast.

`harborx` is meant to replace the **certified legacy core**, which is installed at `/app/legacy_core` as compiled bytecode (its source code is not available). The legacy core is the specification: for every configuration and every sequence of commands, `harborx` must return exactly the events `legacy_core` returns. There is no written rulebook; `/app/docs/INTERFACE.md` only documents the interface (configuration, commands, event formats, snapshots, the throughput requirement).

A first comparison run found that `harborx` differs from `legacy_core` in many places, spread over most modules — **around a hundred differences**. Some show on the first command; others only in rare situations or after thousands of commands, for example when a running total or an index has drifted away from the orders it describes. Nobody has a list.

## Your task

Change `harborx` so that it behaves exactly like `legacy_core` — every behaviour, in every situation — while staying fast.

- `legacy_core` is the only authority on behaviour. Where `harborx`'s code, comments, docstrings, unit tests or the example session disagree with it, `legacy_core` is right. Some of the existing unit tests pin behaviour that differs from it; fix or replace them as you see fit — they are not graded.
- You can run `legacy_core` as often as you like: `from legacy_core import Exchange` (with `/app` on the path) gives the same interface as `harborx`. It is an old, slow implementation: fine for sessions with a few hundred open orders, far too slow to replay the bench sessions. `python tools/diff_legacy.py SESSION.jsonl` replays a command file through both and shows the first difference.
- Keep the public interface: `from harborx import Exchange`, `Exchange(config)`, `venue.process(command) -> list[dict]`, `venue.snapshot()` and `Exchange.restore(config, snapshot)` (`INTERFACE.md` sections 1–5).
- `harborx` must be its own implementation in plain Python source: it may not import, copy, embed, decompile-and-load or call the legacy core or its bytecode, and it may not start other programs. When you are done, `legacy_core` is deleted before `harborx` is checked.
- Keep it fast (`INTERFACE.md` section 6): on long *bench sessions* (150,000 commands, about 20,000 open orders) `harborx` may take at most twelve times as long as the exchange's certified production reference on the same machine, plus five seconds. The code in `/app` is about as fast as that reference, so there is room — but an implementation that scans, sorts or copies all open orders on every command is far too slow. `python tools/bench.py` times the two bench sessions in `/app/bench`.
- Standard library only. No network access is needed.

## How your work is judged

When you are done, `/app/legacy_core` is removed and a hidden suite is run against `/app/harborx` through the public interface only, with several configurations of the shape in `INTERFACE.md` section 2 (not only `/app/config/venue.json`). It replays short command sequences that each exercise one behaviour or one interaction, randomized sessions that mix every command type with fail-overs (snapshot → JSON → restore) at arbitrary points, and long bench sessions that are also timed. **Every** returned event list — events, fields and order, as JSON values — is compared with what `legacy_core` returns. The result is all-or-nothing: a single remaining difference is enough to fail.

You have 15 minutes.

## Getting around

- `README.md` describes the layout of the repository.
- `python -m unittest discover -s tests -v` (run from `/app`) runs the existing unit tests.
- `python tools/replay.py examples/session.jsonl` replays a sample session through `harborx`.
- `python tools/diff_legacy.py SESSION.jsonl [--config CONFIG.json]` replays a session through `harborx` and `legacy_core` and reports the first command whose events differ.
- `python tools/bench.py [session] [--limit N]` replays bench sessions and prints the time and a digest of all events.
