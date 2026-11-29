# Inventory projection contract

## Event stream

An event is a dictionary with exactly these fields (extra fields are ignored):
`event_id` (nonempty string), `sku` (nonempty string), `partition` (nonempty string),
`offset` (nonnegative integer), `version` (nonnegative integer), `kind` (`set`, `add`,
or `delete`), and `quantity` (integer for set/add; null for delete).
Booleans are not integers for this contract. Signed quantities are allowed; there
is no nonnegative-stock constraint. Quantities, versions, and offsets fit signed
32-bit integers. Missing/invalid fields raise ValueError. Do not mutate input objects.

An event ID identifies immutable semantic content: all seven fields above. An exact
redelivery is a no-op, even after restart or in the same batch. Reusing an ID with
different semantic content is a ValueError. Extra fields and dictionary key order
do not affect identity. Each `(partition, offset)` also identifies one immutable
event; two different IDs at that position are a ValueError. Offset gaps are legal,
and previously unseen events below a checkpoint must still be ingested.

## Materialized inventory

For each SKU, replay all distinct stored events sorted ascending by
`(version, event_id)` (Python string ordering breaks version ties). This ordering
is independent of arrival order, partition, offsets, and batch boundaries.
Start absent with quantity zero. `set` makes the SKU present with that quantity;
`add` adds to its current quantity and makes it present (also after a delete);
`delete` makes it absent and resets its quantity to zero. An absent SKU must not
appear in the snapshot, while a present SKU with quantity zero must appear.

## Public API and transactions

`initialize(conn) -> None`: idempotently create or upgrade the database. If the
database has the v1 schema in `schema.py`, preserve all existing events/checkpoints
and rebuild inventory from the stored events using the rules above. Both fresh and
upgraded databases must obey uniqueness rules on future ingestion. Existing v1
data is valid and has no duplicate IDs or stream positions. Initialization must
not commit unrelated changes belonging to a caller's existing transaction.

`apply_batch(conn, events) -> dict`: consume an iterable (possibly a one-shot
generator). Return `{"accepted": N, "duplicates": D}` counting first occurrences
and exact redeliveries in this invocation. Process the entire batch atomically:
any invalid/conflicting event or iteration exception must leave events, inventory,
and checkpoints exactly as they were before this call. Propagate iteration
exceptions unchanged. A rejected batch must leave the connection usable.
If no transaction was active on entry, commit success so another connection can
observe it. If called inside an existing transaction, do not commit or roll back
the caller's other work; a later caller rollback must undo this batch too.

`snapshot(conn) -> dict`: return `{"inventory": {sku: quantity, ...},
"checkpoints": {partition: max_offset_seen, ...}}`. Checkpoints are high-water
marks, NOT evidence that every smaller offset has arrived. Snapshot must not
change the database. Snapshot contents must persist across closing/reopening the
database and across process boundaries. The `events`, `inventory`, and
`checkpoints` tables retain their v1 columns for compatibility with diagnostics.

No network, third-party dependencies, background services, or wall-clock timing
are needed. Tests use sequential calls; concurrent writer performance is out of scope.
