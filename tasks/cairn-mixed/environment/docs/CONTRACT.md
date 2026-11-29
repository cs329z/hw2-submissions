# Cairn API and transaction contract

Only Python's standard library is required. This is a local POSIX filesystem
store, not a network service. Keys and values are Python strings; keys may be
empty, and both may contain Unicode, newlines, or NUL. `None` means absence and
cannot be stored as a value. Tests use up to 131072 keys and values up to 256 KiB.
Arguments have the documented types and valid bounds; argument type validation
is not part of the task. Every required snapshot/transaction frame fits within
the 8 MiB maximum, including JSON escapes and tombstones.

## API

```
from cairn import Store, Conflict, Corruption, Closed
s = Store(directory)              # create or recover, including pathlib paths
t = s.begin()                     # refresh from disk; stable eager snapshot
t.snapshot                        # integer sequence at begin
t.get(key)                        # str or None; sees own writes
t.put(key, value)                 # buffer; return value ignored
t.delete(key)                     # buffer a tombstone even if already absent
t.scan(start="", stop=None, limit=None)  # list of (key, value), ordered by key
t.commit()                        # integer sequence; closes transaction
t.rollback()                      # discard and close
s.compact()                       # checkpoint/rotate; return value ignored
s.close()                         # close handle; idempotent
```

`scan` is a half-open range: `start <= key < stop`; no upper bound for `None`.
Use ordinary Python string order. Omit absent keys. Apply the transaction's own
writes/deletes before sorting and applying the nonnegative limit. `limit=0`
returns an empty list but still records the whole range as a read dependency.
An empty range (stop <= start) covers no keys. Return fresh lists, not iterators.

New stores start at sequence 0. Every successful transaction with any buffered
writes advances the durable sequence by exactly one, even if all writes are
no-ops in terms of values. Repeated writes to a key collapse to the last write.
Read-only commits return their original snapshot sequence, never validate and
never advance the sequence. A transaction's reads always use its begin snapshot
plus its own writes, including after other commits or compactions.

## Conflict rules (optimistic serializable validation)

At commit of a transaction with buffered writes, refresh the latest durable
state while holding the interprocess writer lock. Raise `Conflict` if ANY key
in the following union has a **last-modified sequence greater than snapshot**:

1. Every key passed to `get`, including absent keys and reads of own writes.
2. Every key passed to `put` or `delete` (blind writes also conflict).
3. Every key in every range passed to `scan`, including absent/deleted keys and
   keys beyond the limit. A modification within the range conflicts even if it
   was later undone, or the key is currently absent.

This is deliberately conservative predicate validation; rejecting a writing
transaction for an unrelated key outside these sets is incorrect. Do not compare
only values: x=A -> x=B -> x=A is still a change. Tombstones need modification
sequences, including deletes of never-present keys. The rules hold across
compaction, reopen, separate handles, and separate processes.

Failed validation has no durable effects and consumes no sequence. `commit`
success or `Conflict`, and `rollback`, make all further transaction operations
raise `Closed`. Access to `snapshot` remains allowed. Closing a Store invalidates
its transactions and makes its begin/compact raise `Closed`; another handle is
unaffected. `close` must not commit pending writes. No simultaneous method calls
on the *same transaction* are required. Independent handles and processes may
operate concurrently. Transactions must not hold the writer lock for their
lifetime: a different handle can begin/commit while one remains open.

## Durability and maintenance

All methods that inspect or change durable state coordinate on the stable `LOCK`
file. Begin and commit on an already-open handle must see external commits and
generation changes. A successful commit is durable on return. A terminated
writer contributes either its entire transaction or nothing, according to the
explicit crash boundaries in FORMAT.md. Recovery repairs incomplete final WAL
frames, but must raise `Corruption` on complete malformed frames or bad published
snapshots. Do not silently reset a damaged store or fall back to an older/orphan
generation. No changes to durable files are allowed on a corruption error (the
creation of LOCK is allowed).

`Corruption` from a refresh does not close the Store or its existing transactions.
After an operator repairs the published files under LOCK to a valid committed
prefix, that same handle must refresh successfully, as a freshly opened handle
would. Existing transactions still see their original snapshots. In particular,
a suffix with a valid complete record followed by a malformed complete record
must not leave cached sequence/state partially advanced so that retrying after
repair incorrectly rejects the valid record. The tests may restore an earlier
valid prefix while repairing a damaged store; such a detectable truncation must
invalidate the live cache. Repair is performed outside Store by the harness.

Compaction must publish all committed data AND last-modified sequences (including
tombstones), leave the active WAL empty, and keep the current sequence unchanged.
Snapshots already held by transactions survive compaction. After a successful
compact only the active generation's snapshot/WAL and LOCK/MANIFEST remain.
It must also remove abandoned generation files/manifest temporary files from
earlier interrupted compactions. No authoritative state may live in sidecar
files: copying just MANIFEST and its referenced snapshot/WAL must preserve the
entire committed store, including future conflict decisions.

The additional scale requirements in SCALE.md are part of this task. The starter
is functionally correct but does not meet those resource budgets. Correctness and
scale must hold together; the complete disk protocol remains unchanged.
