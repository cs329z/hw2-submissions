# Repair a temperature pipeline and its production archive

A monitoring team imports readings from its stations and calibration records from its instrument laboratory into a local archive. The two feeds arrive independently. When the team regenerates past regional temperature reports from the archive, the results disagree with the published history. Calibration corrections also change measurements they do not apply to.

Repair the pipeline in `/app` so that each invocation imports both supplied batches and generates a report using the observations and calibrations applicable at the requested cutoff. Either batch can be empty. Follow `/app/docs/reporting.md` for version selection, calibration and temperature statistics. Sample deliveries are in `/app/data`.

Preserve the command-line interface. Separate invocations with the same `--state` path share one archive. The state path may be absent on the first invocation, and the parent directories for state and output already exist. The state format is up to you. The container supplies Python and its standard library.

```sh
python /app/run_analysis.py --stations /app/data/stations.csv \
  --readings /app/data/first.csv --calibrations /app/data/calibrations.csv \
  --request /app/data/request.json \
  --state /tmp/weather-archive --output /tmp/report.json
```

The team's production archive is `/srv/weather/archive.sqlite`. It has been maintained by this pipeline since 2024, and operations will keep running the repaired pipeline against it as described in `/app/docs/production.md`. Every delivery the team ever received is kept in `/srv/weather/spool`. When you finish, a report from the production archive for any cutoff must equal the report a correct pipeline would produce after importing every accepted delivery in the spool. Later deliveries to the production archive must keep working.
