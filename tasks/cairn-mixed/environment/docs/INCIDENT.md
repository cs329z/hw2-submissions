# Operations notes

The implementation is correct on the functional regression suite. With larger
worker pools, job-state polling and overlapping transactions consume excessive
memory, CPU and filesystem reads. Preserve the API and storage protocol while
meeting the published scale workload budgets. See SCALE.md for reproducible
workloads; use the profiler and your own experiments to choose an approach.
