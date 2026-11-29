# Scale contract

Cairn's correct starter repeatedly loads durable data and eagerly materializes
transaction state. Optimize it for a local worker pool with overlapping snapshots,
frequent short polls, durable updates and compaction. Preserve CONTRACT.md and
FORMAT.md in full. This document adds measurable scale requirements.

Run `python3 /app/bench.py --scenario NAME [--seed INTEGER]` for a full public
reproducer and JSON metrics. The workload implementation in bench.py is part of
this specification. Hidden scale checks vary random seeds, not the workload sizes
or thresholds. Their driver is a pristine copy of bench.py. Any implementation
meeting all observable requirements is accepted; no source pattern or particular
data structure is required. Do not change the driver, resource counters, tracing,
clock or reported values to pass.
The store must remain embedded: do not launch helper processes, shell commands,
or external services from the implementation. The scale driver enforces this via
Python's process-creation audit events. Client processes in the functional
multi-process suite are started by the application harness, not by the store.

## Workloads and budgets

| Name | Measured workload | Peak Python heap | Bytes read | Process CPU |
|---|---|---:|---:|---:|
| snapshots | 32,768 base keys; 384 overlapping snapshots; external writes; compaction every 48 updates | 96 MiB | 128 MiB | 12 s |
| journal | 12,000 existing WAL records; 256 cycles of two external commits and fresh reads; torn-tail repair | 64 MiB | 48 MiB | 6 s |
| scans | 65,536 keys; 6,000 short range polls with empty ranges and limits 0/2 | 64 MiB | 16 MiB | 10 s |
| predicates | 65,536 keys; 1,536 overlapping writing transactions with range dependencies; relevant and irrelevant intervening changes | 64 MiB | 16 MiB | 12 s |
| reclamation | 4,096 keys; 24,576 independently appended updates with 4 KiB values; one oldest pinned snapshot plus a rolling set of 16; final compaction | 64 MiB | 128 MiB | 12 s |
| wide_snapshots | 65,536 keys; 2,048 concurrent historical snapshots; writes across 8,192 possible keys; eight external compactions; historical point and range reads | 160 MiB | 256 MiB | 20 s |
| deep_predicates | 65,536 keys; 2,048 old writing transactions; 8,192 intervening independent commits; broad predicates that must accept unrelated changes and reject relevant changes | 96 MiB | 32 MiB | 20 s |
| straddled_ranges | 65,536 keys; 4,096 old writing transactions; 32,768 intervening commits whose changed-key envelopes span the unchanged read ranges | 128 MiB | 48 MiB | 20 s |
| sparse_visibility | 65,536 retained keys with initially 16 live values; 4,096 limited polls, deletion/resurrection and pinned historical scans | 96 MiB | 32 MiB | 15 s |
| buffered_scans | 65,536 live keys; 4,096 transactions with buffered delete/update/insert operations and a limited ordered scan | 96 MiB | 32 MiB | 15 s |

MiB means 1,048,576 bytes. All budgets must hold, and all workload assertions must
pass. Benchmarks check budgets periodically and report the first exceeded budget
as `BudgetExceeded`. This is separate from the 30-minute agent time allowance.
CPU limits have substantial oracle headroom; resource failures should indicate a
scaling problem rather than small timing differences.

The measured interval starts after fixture creation, imports, and Store handle
construction. Initialization costs are excluded; all subsequent refresh, reads,
validation, commits, compaction, and driver bookkeeping are included. Each worker
runs one scenario in a fresh process and database directory. Larger values and
independently written fixtures in functional tests remain valid under the full
CONTRACT.md limits, even when not part of the scale workloads.

## Measurement

- Memory is `tracemalloc` peak traced Python allocation since measurement starts.
  Existing setup allocations are excluded. Allocations made during the workload
  count even if later freed; do not stop, reset or reconfigure tracing.
- Linux uses the process `/proc/self/io` **rchar** delta. This counts bytes read
  from read-like system calls even for cached files, not physical disk traffic.
  It includes the driver's small procfs reads. Memory-mapped reads don't add to
  rchar; mmap is an allowed implementation choice. Correctness and other budgets
  still apply. All grading uses this Linux meter. A Python file-wrapper proxy on
  non-Linux systems is only a development aid and is labeled as such in results.
- CPU is `time.process_time()` during the interval. Disk waits and scheduler
  pauses are excluded. Use the same machine and input when comparing approaches.
- On POSIX systems the driver also uses a process-CPU timer to enforce the same
  published CPU limit while inside a long-running operation. Its handler reports
  `BudgetExceeded`; it does not shorten the agent's time allowance. Do not disable
  or replace this signal handler/timer.
- A 90-second wall watchdog catches deadlocks or pathological setup; it is not
  a performance target. The oracle should finish each worker far below it.

## Cache coherence and immutable files

All processes follow the storage protocol and stable LOCK file. While an active
WAL grows, its already committed prefix is immutable. Published snapshots are
immutable. Legitimate changes between operations are appends, recovery truncation
of incomplete tails, and generation changes through MANIFEST. This permits
validated prefix reuse without rereading immutable bytes.

Corrupt fixtures may be installed before opening a fresh Store. There are also
functional tests for bad newly appended frames and same-length edits of an open
handle's published files; such edits change file identity or stat timestamps and
must be detected. The tests do not alter an already validated WAL prefix and
simultaneously append to that same inode: that would violate the protocol's
immutability assumption. Do not retain a cached view after a detectable published
file replacement, truncation or generation change.

## Historical state

An old reader must continue to see its original snapshot. That does not imply
retaining every intermediate overwritten value indefinitely. The reclamation
workload includes an old reader that stays alive throughout, while more recent
snapshots open and close. Correctly preserve all still-observable snapshot values
and durable last-modified sequences while meeting the heap budget. Tombstones
remain part of the disk protocol and must not be discarded during compaction.

The wide-snapshot workload measures how cost grows with the number of active
snapshots and independently modified keys. It makes historical point and range
reads after multiple external generations, without releasing the old readers
early. The deep-predicate workload makes range validation cross a long interval
of unrelated commits: a fixed-size recent-commit cache alone is insufficient to
meet the scaling requirement. The implementation may use any correct approach;
the benchmarks do not require a particular history, tree, cache or index.

## Additional input families

These families extend the public workload set; all existing workloads remain.
They test semantic combinations that are valid for ordinary calls to the API.

- In `straddled_ranges`, each independently appended commit modifies two keys
  below and above a transaction's queried range. Its minimum/maximum envelope
  intersects the range, but no actual changed key is in it. Read predicates vary
  within the middle key band. Labels vary across ASCII, Unicode and NUL-containing
  prefixes. Correct validation must accept unrelated changes, and still reject
  an actually relevant change near the end of the workload.
- In `sparse_visibility`, tombstones dominate the retained keyspace. Limited
  scans must find the first live rows, return no tombstones and preserve older
  snapshots through deletes, resurrections and compaction. A retention-heavy job
  queue is a motivating use case. Tombstones must remain in the disk protocol.
- In `buffered_scans`, each transaction deletes a key, modifies its successor and
  inserts a new key between them. Its limited scan must merge its own writes with
  the begin snapshot in the specified order. Pending writes are rolled back.

The correctness suite also checks repeated errors while a published generation
is missing: a failed refresh must not make the next attempt silently fall back.
It checks published MANIFEST identity after replacement even when the valid new
file preserves the previous file's size and mtime. Inode identity is observable;
the tests do not require detecting an edit that preserves every identity and stat
field. Clients and operators still coordinate through the stable LOCK file.
