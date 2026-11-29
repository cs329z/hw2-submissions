Hi, this is the forecasting team. We compute hourly demand features for our model from store events.

The contractor who built the pipeline is gone, and no code survives, only the specification and the pipeline's last output for the past year's exports. Please write the pipeline from scratch: rebuild it so it reproduces the surviving output, and produces the same kind of output for new exports.

What you have:

- `/app/FEATURE_SPEC.md`, the specification: the input files and the output format.
- `/app/data/`, the past year's exports (March–November 2026) from our two stores, New York and Berlin, and the surviving sample output in `/app/data/expected.csv`. The events file is in chronological order. The surviving report is the pipeline's last output, and like any record kept over time it may contain a few errors, so use your judgment about which rows to trust.

What to build:

Write a Python package called `pipeline` in `/app`, runnable from `/app` as:

```
python -m pipeline --data <data-dir> --out <enriched.csv>
```

It must read the input CSVs from `<data-dir>` (a directory holding `events.csv` and `stores.csv` in the format the specification describes) and write the enriched output to the `<enriched.csv>` path given by `--out`, in exactly the format the specification describes (`enriched.csv`: one row per event, sorted by `event_id`, with columns `event_id`, `store_id`, `prev_day_same_hour_total_usd`).

You can compare your pipeline's output against the surviving sample output. That sample is the only record of how the figures were calculated: study the inputs and the sample output together and rebuild the pipeline so it reproduces them.

Requirements:

- After your work, `cd /app && python -m pipeline --data <data-dir> --out <enriched.csv>` must write the same kind of output the pipeline used to write (same rows, same values), **for any valid data directory as described in the specification, not just the exports in `/app/data/`**. We will compare the two on other exports, and the surviving sample output is what pins down the expected behaviour.
- A full year of exports must finish within **60 seconds**.
