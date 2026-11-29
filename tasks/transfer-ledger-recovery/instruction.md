# Repair the durable transfer ledger

Our queue delivers ledger events out of order and sometimes redelivers entire
batches. The service in `/app/ledger` currently loses pending work and can apply
transfers twice or expose half a transfer. Repair it without changing the public
API. Read `/app/CONTRACT.md` for the complete behavior and `/app/INCIDENTS.md` for
production examples. Run the supplied smoke tests with
`python -m unittest discover -s tests -v` and add your own regression tests.

The entry point is `from ledger import Ledger`. Implement `Ledger(path)`,
`ingest(batch_id, events)`, `snapshot()`, and `close()`. Use Python's standard
library and a SQLite file at the supplied path; no service or network is needed.
You may change the implementation and database schema. Fresh databases and
reopening databases created by your implementation are tested; migration from
old starter databases is not required. All ordering, validation, retry, atomicity,
and concurrency requirements in CONTRACT.md are part of the task.
