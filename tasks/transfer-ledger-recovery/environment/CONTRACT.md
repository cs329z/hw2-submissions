# Public API and ledger contract

`Ledger(path)` opens or creates a SQLite-backed ledger. Multiple instances and
processes may use the same file. `close()` releases resources. `snapshot()` and
`ingest(batch_id, events)` return ordinary dictionaries of this form:

    {"accounts": {"alice": {"balance": 10, "seq": 1}},
     "applied": ["event-1"], "pending": []}

Account keys and both ID lists are lexicographically sorted. Include every
account mentioned in any accepted event, even if its balance and seq are zero.
Balance and seq are integers. Initially both are zero. Money is in integer units.
No accepted event is discarded, including pending events. Snapshot is detached:
changing a returned dictionary must not change ledger state.

## Events

Only these exact dictionary shapes are valid (no missing or extra fields):

    {"id": "d1", "kind": "deposit", "account": "alice", "seq": 1, "amount": 10}
    {"id": "t1", "kind": "transfer", "source": "alice", "target": "bob",
     "source_seq": 2, "target_seq": 1, "amount": 7}

IDs and account names are nonempty strings; compare them exactly, without
trimming, case folding, or Unicode normalization. Sequence numbers and amounts
are positive Python integers; booleans and floats are invalid. A transfer must
have different source and target accounts. Batch IDs must be nonempty strings;
`events` must be a list (an empty list is valid). Invalid input raises ValueError.

An event ID is globally unique. Redelivering an identical event is a no-op;
reusing its ID with different content raises ValueError. Also, one account's
sequence slot may belong to only one event, including pending events. A transfer
claims one slot on each of its two accounts. A different event claiming an
occupied (account, seq) raises ValueError, even within the same batch.

## Replay and pending work

A deposit can apply only when its seq is exactly the account's current seq + 1.
A transfer can apply only when BOTH sequence slots are next AND its source
balance is at least its amount. Applying it debits the source, credits the
target, and advances both sequences together. Never permit a negative balance.
An event missing a predecessor or sufficient funds stays pending; accepting it
is not an error. Never skip a sequence gap. Cyclic dependencies remain pending.

After accepting a batch, repeatedly apply eligible pending events until none
remain. Reconsider events from earlier batches too. If several are eligible,
choose the lexicographically smallest event ID each time. Deposits and transfers
follow the same ordering rule. The returned snapshot must reflect this fixed
point. Read-only snapshot() does not add events. Do not use arrival order as
ledger order, and do not make assumptions about the number of accounts/events.

## Batch retries and atomicity

Batch identity is its SET of full event records: list order, dictionary key
order, and repeated copies of an identical event do not matter. Retrying a
batch ID with that same set is allowed and returns the CURRENT ledger snapshot,
not the snapshot from the original call. Retrying it with different records
raises ValueError. A distinct batch may repeat already accepted events.

Validation, batch receipt, event insertion, and replay are one transaction.
If any record or conflict is invalid, the entire call leaves the logical state
unchanged: no new accounts, events, occupied slots, sequence advances, or receipt.
The caller must be able to correct the input and reuse the failed batch ID.
The input list and its dictionaries must not be mutated.

Every successful ingest is durable across close/reopen and process restart.
Interrupted, uncommitted transactions must not be visible. Concurrent calls
from independent processes on one file must behave like a serial execution:
no lost events, double credits, partially visible transfers, or stale snapshots.
Concurrent construction of Ledger on a fresh file must also work. Wait/retry
ordinary brief SQLite write contention (up to 10 seconds); do not surface
'database is locked' for a short overlapping transaction. Readers must see a
single committed state, never a mixture of balances and event statuses from
different commits. No caller has to coordinate locks or call a flush method.
