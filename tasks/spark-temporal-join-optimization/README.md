# Spark Temporal Join Optimization

## Overview

This task evaluates an Agents approach towards optimizing a spark job. Tasks that require processing data can be heavily impacted by the nature of the data. While the code looks fine issues like data skew and partition schemes can heavily impact the runtime of a job. A slow running job is given and the agent must speed up a PySpark job that audits marketplace orders. The job exports orders whose ship-from address differs by more than five single-character edits from the seller's registered address at the time of sale. The starter produces the correct CSV, but the join compares orders against many historical versions for busy sellers.

## What This Task Tests

- **Spark performance diagnosis** — Use physical plans, stage timings, and data distributions to identify where the job spends time.
- **Temporal joins** — Find the registration in effect for each order, including orders at a registration change and registrations with no end timestamp.
- **PySpark optimization** — Reduce the work performed by the join while preserving the export's contents and format.
- **Empirical validation** — Compare the baseline and candidate on the same cluster and verify that the candidate produces the same rows.

## Environment Details

- **Base image** — `apache/spark:4.3.0-python3`.
- **Cluster** — One standalone master and two workers, with one single-core executor per worker.
- **Resources** — 2 CPUs, 6 GiB RAM, and 10 GiB storage.
- **Timeouts** — 900 seconds for the agent and 900 seconds for the verifier.
- **Inputs** — Parquet datasets in `$DATA_DIR/orders` and `$DATA_DIR/sellers`. The default data directory is `/app/data`.
- **Profiling** — `/app/bin/profile-export.sh baseline` and `/app/bin/profile-export.sh candidate` record physical plans, stage timings, and output checks.

## Task Requirements

1. Optimize `/app/jobs/export_ship_from_mismatches.py`. The verifier runs it with `spark-submit` and the supplied cluster settings. Profiling the starter is a way to diagnose the slowdown.
2. Preserve the effective registration for each order. The interval includes `valid_from` and excludes `valid_to`. A null end means the registration is still effective.
3. Write one headered `part-*.csv` to `$DATA_DIR/output/ship_from_mismatches/` with the required columns and every qualifying row, including duplicate orders. See [instruction.md](instruction.md) for the exact output contract.

## Verification

1. [The verifier](tests/test.sh) generates two datasets with different seller histories. One has long runs of unchanged registration snapshots. The other has sellers that rotate among fulfillment sites and receive bursts of orders.
2. It checks the header and compares the full CSV row multiset, including duplicates, against expected rows generated from the registration chosen for each order.
3. It times the reference and the submitted job on the same cluster. Each pair uses the larger of 1.30 times the reference runtime or the reference runtime plus 6 seconds as the limit.
4. If the first timing is within 3 seconds or 15% of its limit, whichever is larger, rounded up to whole seconds, the verifier runs two more pairs. At least two of the three must meet their own limits. Every measured run must pass the CSV check.
5. The reward is 1 when both datasets pass correctness and timing, and 0 otherwise.

## Difficulty

- **Category** — Data engineering.
- **Difficulty** — Hard.
- **Challenge** — An optimization that works when neighboring registrations are identical can still be too slow when sellers change sites frequently.
- **Local validation** — On Spark 4.3.0, the oracle earned full credit on both datasets, taking 14 seconds each against a 22-second limit.
