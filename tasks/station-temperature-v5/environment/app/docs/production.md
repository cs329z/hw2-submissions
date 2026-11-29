# Production archive and delivery spool

Operations run `run_analysis.py` once per delivery, always with:

- `--stations /srv/weather/stations.csv`
- `--state /srv/weather/archive.sqlite`

The archive at that path was created by the pipeline in `/app` in May 2024 and has been updated by every accepted delivery since.

## Spool

Every delivery the team has received is kept, unchanged, in `/srv/weather/spool`. `manifest.jsonl` lists one delivery per line in the order it was received. Each entry has:

- `seq`: the receipt sequence number.
- `received_at`: when the delivery arrived, in the UTC timestamp format of `reporting.md`.
- `status`: `accepted` if its invocation succeeded, or `rejected` if the invocation exited with an error. A rejected invocation imported nothing. The sender later resent a corrected delivery.
- `readings`: the readings file name in the spool.
- `readings_format`: `current` or `legacy` (see below).
- `calibrations`: the calibrations file name in the spool. Calibration files have always used the format in `reporting.md`.

Each delivery is one invocation, with its readings file and its calibrations file. Either file can contain only a header.

## Legacy readings format

Station feeds used the legacy format until the end of 2024. A legacy readings file has the header `station,local_time,reading,qc`:

- `station` is the station ID.
- `local_time` is the observation time as `YYYY-MM-DD HH:MM` in the station's local standard time. That is UTC plus the station's `utc_offset_minutes` from the registry. Seconds are always zero.
- `reading` follows the rules for `temperature` in `reporting.md`, including blank and -9999 for missing data.
- `qc` is `OK` for a valid reading or `WD` for a withdrawn one.

Legacy files have no publication timestamp. Every row in a legacy file is a version published at the delivery's `received_at`.

Before calling the pipeline, operations converted each legacy file to the current format with `/app/tools/convert_legacy.py`. The pipeline itself only accepts the current format, and all future deliveries use it.
