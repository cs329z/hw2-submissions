Optimize Cairn, a correct but unscalable embedded transactional key-value store.
The implementation in `/app/cairn` passes the functional regressions, but fails
the production-sized workload budgets in `/app/docs/SCALE.md`.

Preserve the full API in `/app/docs/CONTRACT.md` and the existing on-disk protocol
and crash boundaries in `/app/docs/FORMAT.md`. You may redesign the implementation
and data structures; no particular algorithm or module layout is required. All
requirements must hold together: an efficient implementation that breaks isolation,
recovery, conflict validation, lifecycle rules or file compatibility is incorrect.

Useful commands:

```
cd /app
python3 -m unittest discover -s public_tests -v
python3 bench.py --scenario snapshots
python3 bench.py --scenario journal
python3 bench.py --scenario scans
python3 bench.py --scenario predicates
python3 bench.py --scenario reclamation
python3 bench.py --scenario wide_snapshots
python3 bench.py --scenario deep_predicates
python3 bench.py --scenario straddled_ranges
python3 bench.py --scenario sparse_visibility
python3 bench.py --scenario buffered_scans
```

The benchmark code and exact budgets are public. Profile, experiment, and save
your implementation in `/app/cairn`. The verifier runs its own pristine workload
driver with different random seeds, plus independent functional/disk/crash and
multi-process tests. Changing the public driver or documents does not change the
grading contract. The workload's resource counters must not be altered or disabled.

The workload families include dense and mostly deleted keyspaces, buffered
writes mixed with scans, and unrelated modifications on both sides of range
predicates. Correctness checks use independently modeled mixed histories and
exercise recovery and file identity across repeated refresh attempts. Preserve
all string-key, tombstone, snapshot and conflict semantics across these cases.

Python's standard library is sufficient. No external service, third-party package,
GPU or internet access is needed to solve the task. Keep imports compatible with
`from cairn import Store, Conflict, Corruption, Closed` using `/app` on PYTHONPATH.
All persistent authoritative state must stay in the documented published files.

You have 30 minutes. Save working progress as you go.
