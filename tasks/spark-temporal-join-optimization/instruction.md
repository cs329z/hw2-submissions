# Speed up the historical ship-from mismatch export

The marketplace audit team is backfilling an export of orders shipped from an address more than five single-character edits away from the seller's registered address at the time of sale. The job produces the right CSV but runs too slowly. Diagnose the slowdown and optimize `/app/jobs/export_ship_from_mismatches.py`.

## Data and output

Read the Parquet directories `orders` and `sellers` under `DATA_DIR` (default `/app/data`). Registration intervals for each seller do not overlap. A registration takes effect at `valid_from` and ends just before `valid_to`. A null end means it is still effective. Every input order has one effective registration. Use the registered address and seller name from that record, including for orders at a change of registration.

Write one headered `part-*.csv` in `$DATA_DIR/output/ship_from_mismatches/`. Use exactly these columns in order:

```text
order_id,seller_id,seller_name,ship_from_address,registered_address,amount
```

Keep every qualifying input row, including repeated records. Row order is immaterial.

## Investigation and acceptance

The verifier runs `spark-submit /app/jobs/export_ship_from_mismatches.py` on a fresh Spark 4.3.0 standalone cluster with the supplied settings and two single-core executors.

You have 15 minutes for the task. Run long Spark commands in the background and check their logs between shell calls.

The verifier runs the job on fresh datasets with different order and registration histories, using Spark 4.3.0 with two single-core executors. On each dataset, the job must produce the required CSV rows, including duplicates, and finish within the greater of 1.30 times the reference runtime or the reference runtime plus 6 seconds. Both jobs run on the same cluster and are timed in whole seconds. The verifier repeats close measurements.

Optional profiling is available via /app/bin/profile-export.sh baseline and /app/bin/profile-export.sh candidate.