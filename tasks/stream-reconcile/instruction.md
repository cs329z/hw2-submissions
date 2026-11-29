# Repair the inventory stream reconciler

Our warehouse consumes an at-least-once event stream into a SQLite inventory projection.
After a consumer restart, stock sometimes doubles; late events can also erase newer stock.
Repair the Python package in `/app/reconcile` so replay and restart are safe.

Read `docs/contract.md` for the complete event, transaction, and API contract, and
inspect the existing schema and public regression test. Preserve the public functions
`initialize(connection)`, `apply_batch(connection, events)`, and `snapshot(connection)`
exported from `reconcile`. You may change implementation and add schema objects, but
existing v1 databases must upgrade without losing their stored events or checkpoints.
Use Python's standard library only. Tests call the API with ordinary `sqlite3.Connection`
objects, including file-backed databases reopened in a new process.

The deliverable is the repaired package, not precomputed output. Validate it with
`python -m unittest discover -s tests -v` and your own regression cases. Hidden tests
exercise the documented contract with different IDs, event orders, and batch boundaries.
