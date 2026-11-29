# Design notes: flash-kv

Not used by Harbor. These notes cover how the task is built and validated.

## Capability

**Power-loss-safe storage on raw flash**: the problem embedded storage engines such as
littlefs, SPIFFS and FlashDB solve. Build a transactional key-value store on a NOR chip
where programs can only clear bits, only whole 4 KiB sectors can be erased, power can
fail *in the middle of* a program or erase, and sectors wear out. It must survive power
loss at every point (commit, garbage collection, recovery), keep transactions larger
than a sector atomic, and spread erases evenly.

## Why this task (history)

| task | idea | Gemini 3.8 Flash |
|------|------|------------------|
| saas-metrics-report | fix a pipeline to match a finance spec | 6/6 pilots passed |
| legacy-invoicer-port | black-box characterization of a billing service | 5/5 final + most pilots passed |
| crashsafe-kv | crash-consistent KV store on a block device with a write cache | 5/5 final passed (one genuine pilot failure) |
| flash-kv v1 | this task with transactions ≤ 3,000 bytes | 4/7 passed (1/2 pilot, 3/5 final) |

On crashsafe-kv, Gemini repeatedly wrote correct log + superblock designs. Two things made
that possible: the block device allowed **overwriting** blocks, and a write was either old
or new per 64-byte sector. flash-kv removes both crutches and adds more axes:

1. **No overwrites.** In-place superblocks and rewritable rings are impossible. The store
   needs a flash translation layer: sector headers, append-only records, and garbage
   collection that copies live data out of a sector before erasing it.
2. **Power loss mid-operation.** An interrupted program leaves an arbitrary subset of the
   intended bits cleared, often a byte-exact *prefix* of the record. An interrupted erase
   leaves a half-erased sector, possibly with only a few stray 0 bits. Recovery must
   detect both and must never program new data onto torn bytes, because AND semantics
   would silently mix them.
3. **Wear leveling.** max erases ≤ 1.5 × mean + 3. The default "greedy" collector (reclaim
   the emptiest sector) concentrates erases on hot sectors and fails.
4. **Transactions larger than a sector.** See below.

## Version history (pilots)

**v1**: a transaction always fit in one sector (limit 3,000 bytes), live limit 24,000.
Gemini passed 4/7. The 3 genuine failures were writing a record on top of torn bytes and
(twice) deletes resurrected by garbage collection. Every passing design used the same
shortcut: **one checksummed record per transaction, written with one `program()` call**,
so atomicity came for free from the record CRC.

**v2 (current)** made three changes.

- **Transactions up to 7,000 bytes**, larger than a 4 KiB sector (the spec and the
  instruction say so). A transaction must be written as several records, usually across
  two or three sectors, and atomicity has to be designed:
  - a commit marker (LAST record), with buffered records applied only once it is read;
  - an unfinished transaction's records discarded when the next transaction starts, and
    its sequence number never reused;
  - each op's GC location being the sector of *its* record;
  - enough free sectors kept for a two-sector commit plus garbage collection;
  - out-of-order reclamation that never erases a transaction's LAST record while its
    earlier records still hold live data.
- **Fuller flash:** live data up to 32,000 bytes, half the chip (key sets scale with the
  limit). The oracle passes at up to 48,000. On v1-style workloads the v1 passing designs
  still pass at 32,000, so this adds pressure on garbage collection rather than proven
  difficulty.
- **A delete-heavy workload (`tombstones`).** It targets the bug class behind both v1
  final-run failures, catching those designs with 1,789 and 1,252 violations; churn_full
  catches one of them with 325.

Replayed against v2, all 4 v1 passing designs score 0: each `program()`s a whole
transaction across a sector boundary. They still pass every other workload.

**v2 pilot (5 attempts): 1/5.** The pilot's verifier files were swapped mid-run, so
each attempt was rebuilt from its trajectory and regraded with the v2 verifier. The
regrade matches Harbor's grades exactly where Harbor used v2. Those logs are kept locally
and are not in the repo. The 4 failures were all genuine:
- wrong state after a second power loss;
- all data lost after a second power loss;
- power loss during recovery breaks the store, and deleted keys come back;
- power loss in the middle of a multi-sector transaction loses everything.

**Final run: 0/5 (the submitted artifacts).** Oracle 1/1. All five attempts
submitted on their own, using 31–136 steps and 12–23 minutes (the limit is 40), with no
exceptions. Every failure is a genuine crash-safety or garbage-collection bug:

| attempt | what breaks |
|---------|-------------|
| 9Hdmi78 | its garbage collector raises `KeyError` during an ordinary run with no power loss (3 workloads); elsewhere, wrong state after a second power loss |
| BV6TdZ6 | after recovering from a torn write it trusts a garbage sequence number, which overflows (`struct.error`) on the next commit; elsewhere, lost or wrong keys after power loss |
| XNeWEWn | power loss during a commit leaves a state that is neither before nor after it |
| mSLUA7A | power loss during a commit leaves a mixed state (up to 2,230 violations on huge_txns) |
| tuGAngR | data lost after a second power loss (12 of 30 keys left) |

## The oracle (`solution/kv.py`)

- **Records.** A record (magic, flags, payload length, txn_seq, whole ops, CRC) is one
  `program()` call. A transaction is one or more records; the final one has the LAST flag.
- **Recovery.** Buffers a transaction's ops and applies them only at LAST. A record with a
  new txn_seq discards the buffer, and `next_txn_seq` is always past every seq seen,
  finished or not.
- **Sector headers** are programmed only *after* the erase completes, so a half-erased
  sector never looks valid. A CRC failure, or non-0xFF bytes in free space, *seals* that
  sector: it is never programmed again.
- **Locations.** Each op's location is the sector of its own record. Every transaction is
  tracked by the sectors holding its records and by the number of keys whose latest op it
  holds.
- **Garbage collection** is FIFO, with 3 spare sectors:
  - copy the oldest sector's live data forward as a new transaction, then erase it;
  - deletes in the oldest sector can be dropped;
  - the fallback (erase a fully superseded sector out of order) covers states left by
    repeated power loss during collection. It never erases a sector holding a latest
    delete, or a record of a transaction that still holds a latest op.

## Verifier (`tests/verify.py`, `tests/harness.py`)

**Workloads.** Eight hidden workloads (`tests/workloads.py`):

| workload | what it is |
|---|---|
| small | exhaustive crash checks |
| churn_full | churn at the 32,000-byte limit |
| big_txns | 8, 14 or 24 puts, up to ~6,900 bytes |
| tiny | 650 one-op transactions |
| edge | edge cases |
| cold_hot | 117 cold keys written once plus 2,600 hot transactions (wear) |
| huge_txns | 70 transactions of 22–27 ops with deletes, all near the 7,000-byte limit |
| tombstones | delete-heavy churn at the live limit |

**Record phase.** Runs the workload, records every program and erase, and checks
read-your-writes and sector erase counts against the wear bound.

**Check phase** (separate process). For every moment (format, staging, commit, right after
each commit returns), rebuild the chip and generate images:
- between operations;
- the in-progress program cut after N bytes, or missing its last bytes;
- random per-bit partial programs;
- partially erased sectors (prefix, nearly done with stray 0 bits, random bits).

Each image is recovered and must equal exactly an allowed committed state. A sample also
checks power loss during recovery and after continuing on a recovered store (retrying the
same transaction, or a different smaller one first).

**Isolation.** Both phases run as `nobody` under an audit hook that blocks file writes,
sockets and subprocesses. An overall time budget writes a reward before Harbor's verifier
timeout.

## Validation (`python tasks/flash-kv/validation/validate.py`)

| variant | expected | result |
|---------|----------|--------|
| oracle | 1 | 1 (34,781 recoveries, ~18 s) |
| oracle with two other seed sets for workloads and tears | 1 | 1, 1 |
| alternative: 4 spare sectors instead of 3 | 1 | 1 |
| alternative: 64-byte sector header | 1 | 1 |
| alternative: one record per op (shared txn_seq, LAST on the final op) | 1 | 1 |
| stub | 0 | 0 |
| in-memory store that never writes flash | 0 | 0 |
| append after a torn record (no sealing) | 0 | 0 |
| records trusted without a CRC check | 0 | 0 |
| free sector reused without erasing it first | 0 | 0 |
| victim erased before its live data is copied | 0 | 0 |
| each op committed as its own transaction (commit not atomic) | 0 | 0 |
| greedy GC (no wear leveling, out-of-order erases) | 0 | 0 |
| garbage collection never runs | 0 | 0 |
| records applied before the LAST record (partial transaction visible) | 0 | 0 |
| txn_seq of an unfinished transaction reused after recovery (fragments merge) | 0 | 0 |
| unfinished transaction not discarded when a new txn_seq starts | 0 | 0 |
| every op located in its transaction's last sector (GC misses live data) | 0 | 0 |
| only 1 spare sector (assumes a transaction fits in one sector) | 0 | 0 |
| v1 Gemini designs, replayed from trajectories (4 passed v1, 3 failed v1) | 0 | 0 (all 7) |

The script refuses to run if any patch doesn't match the oracle exactly once. Building
this table also improved the verifier: the first version passed "records trusted without
a CRC check", because uniformly random partial programs almost never leave a record's
header intact. Prefix-torn programs (what real chips produce) and nearly finished erases
were then added to the images.

**Known gap.** The oracle's out-of-order fallback (erasing a superseded sector when there
is no room to copy) is rarely reached. The variant that drops its "don't orphan a LAST
record" check still passes. Missing a bug makes the task easier, not unfair.

**A harder v3 was built** (kept locally, not in the repo). It adds bounded mount and lookup
reads, which need an on-flash index. It wasn't needed: v2 already met the difficulty bar.
