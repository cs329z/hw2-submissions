# Demand features: specification

The forecasting model takes one enriched row per store event. The pipeline's last output for the past year's exports survives in `data/expected.csv`, so you can compare your work against the sample. That sample, together with the input exports, is the only record of how the figures were calculated.

## Input files

- `events.csv`, one row per event: `event_id`, `store_id`, `local_timestamp`, `value_usd`. The rows are in chronological order.
- `stores.csv`, one row per store: `store_id`, `city`.

## Output file

`enriched.csv`, one row per event, sorted by `event_id`, with columns `event_id`, `store_id`, `prev_day_same_hour_total_usd`.
