# harborx — Harbor Exchange order-handling core

Pure Python 3.12, standard library only.

## Layout

| path | what it is |
|---|---|
| `docs/INTERFACE.md` | the interface: configuration, commands, events, snapshots, throughput |
| `legacy_core/` | the certified legacy core, bytecode only — the specification of the behaviour |
| `harborx/` | the package; `Exchange` is the entry point |
| `config/venue.json` | production configuration (INTERFACE.md section 2) |
| `tests/` | unit tests |
| `tools/replay.py` | replays a JSON-lines command file and prints the events |
| `examples/session.jsonl` | a short sample session for the production configuration |
| `bench/` | two long bench sessions and their configuration (INTERFACE.md section 6) |
| `tools/bench.py` | replays bench sessions; prints time, rate and a digest of all events |
| `tools/diff_legacy.py` | replays a session through `harborx` and `legacy_core`, reports the first difference |

## Interface

```python
from harborx import Exchange

venue = Exchange()                 # production configuration; or Exchange(config_dict)
events = venue.process({"type": "phase", "symbol": "ALFA", "to": "call"})

saved = venue.snapshot()           # JSON-serialisable
standby = Exchange.restore(config_dict, saved)
```

`process` takes one command (INTERFACE.md section 3) and returns the list of events it caused
(section 4).

## Modules

| module | responsibility |
|---|---|
| `exchange.py` | command dispatch, order life cycle, phases and auction uncross, queries |
| `validation.py` | entry checks for new orders and amendments |
| `matching.py` | continuous matching loop, fill-or-kill test |
| `book.py` | price-time priority book, iceberg slices, running totals per price level, change counter |
| `auction.py` | indicative price and auction eligibility |
| `stops.py` | parked stop orders, index by stop price, trigger test |
| `risk.py` | open-order and position limits |
| `fees.py`, `accounts.py` | fee schedule, member accounts |
| `marketdata.py` | day statistics, quote and indicative publication |
| `session.py` | trading phases |
| `snapshots.py` | fail-over snapshots |
| `config.py`, `model.py`, `events.py` | configuration, order model, event constructors |

## Running things

```bash
cd /app
python -m unittest discover -s tests -v
python tools/replay.py examples/session.jsonl
python tools/bench.py                 # a few seconds per session with the code as shipped
```
