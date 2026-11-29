# Historical temperature reports across batch deliveries

Each invocation imports one readings CSV and one calibrations CSV and writes one report. The feeds arrive independently. The archive retains all distinct versions from successful invocations at the same state path. Batches can arrive out of publication order, can contain only a header, and can repeat some or all rows from any previous batch. A reading version is identified by its station ID, observation timestamp, and publication timestamp. A calibration version is identified by its station ID, calibration window ID and publication timestamp. Copies of the same version have identical fields. Importing a repeated version has no effect.

The report reflects the archive as it exists after importing the current batch. `as_of` limits which publication timestamps can affect the report. It does not limit which versions are stored. A late import with a publication time at or before the cutoff can change the reconstructed report. A late import published after the cutoff cannot affect that report, but may affect a later report even if that later invocation imports an empty batch. Calls may request cutoffs in any order.

## Input fields

Files are UTF-8. CSV files have headers. File names and CSV row order carry no meaning.

- The station CSV has `station_id,unit,utc_offset_minutes`. IDs are unique, nonempty strings and must be preserved exactly. The unit is `C` or `F`. The UTC offset is an integer number of minutes east of UTC, from -840 through 840. The registry contents stay consistent for all calls using one archive.
- Each batch has `station_id,observed_at,published_at,status,temperature`. Every ID refers to a registered station. Both timestamps use `YYYY-MM-DDTHH:MM:SSZ` in UTC, with publication at or after observation. Status is `valid` or `withdrawn`. A withdrawn row can carry a temperature. After trimming whitespace, a blank temperature or a numeric value equal to -9999 represents missing data. Other readings are finite decimal values from -150 through 150 in the station's unit.
- The calibration batch has `station_id,window_id,valid_from,valid_until,published_at,status,adjustment_c`. All three timestamps have the same UTC format. `window_id` is a nonempty identifier scoped to a station. The window begins at `valid_from` (inclusive) and ends at `valid_until` (exclusive). The start precedes the end. The two boundaries can change in a later version. Status is `valid` or `withdrawn`. The adjustment is a finite decimal from -50 through 50 in degrees Celsius. A withdrawn row can carry an adjustment. After cutoff and version selection, valid windows for a given station never overlap.
- The request JSON contains `as_of` in the UTC timestamp format above, `baseline_start` and `comparison_start` as local dates in `YYYY-MM-DD` format, and `days` as an integer from 1 through 31. The later comparison window does not overlap the baseline. Each window includes its start date and the next `days - 1` dates.

## Select readings and compute the comparison

1. A logical reading is identified by station ID and observation timestamp. Select its version with the greatest publication timestamp at or before `as_of`. If there is no such version, the reading is absent. Only after selection, discard a selected version if it is withdrawn or missing. Its older versions do not fill the gap.
2. Independently select the newest calibration version at or before `as_of` for each station and window ID, then remove selected versions marked withdrawn. Apply the surviving window for that station that covers the reading's UTC observation timestamp. If none covers it, exclude the reading. A later revision can change the calibration of readings already in the archive. A withdrawn window never falls back to its older versions.
3. Convert Fahrenheit to Celsius by subtracting 32 and multiplying by 5/9. Add the applicable window's adjustment to the resulting Celsius value, or to the original value if the input was Celsius. Add the station's time offset to the observation timestamp and take the date to find the local day. Take the arithmetic mean of the adjusted readings for each station and local day.
4. Pair dates at the same zero-based offset from their respective window starts, separately for each station. Keep a pair only if it has a mean on both dates. For each pair, subtract the baseline mean from the comparison mean. Zero readings and zero changes are valid.
5. A station's change is the arithmetic mean of its paired daily changes. The regional change is the arithmetic mean of the contributing station changes, giving each station equal weight. Carry unrounded results through all calculations.

## Report

Write a UTF-8 JSON object with exactly these keys:

- `stations`: an object with all registered station IDs as keys. Each station has exactly `pairs` and `mean_change_c`. The `pairs` object uses decimal day offsets as string keys, such as `"0"`, and includes only valid pairs. Each pair has exactly three numbers named `baseline_mean_c`, `comparison_mean_c`, and `change_c`. Use null for `mean_change_c` when a station has no pairs.
- `contributing_stations`: the integer count of stations with pairs.
- `regional_change_c`: the regional temperature change, or null when no station has pairs.

JSON key order and indentation do not affect the result. The numeric comparison uses an absolute tolerance of 0.00000001 degrees Celsius. Each invocation uses the supplied output path and must work in a fresh process.

## Example sequence

The example registry has one station. Import `first.csv` and `calibrations.csv` together. The baseline is 10 and the comparison is 20 degrees Celsius, with zero adjustment in both windows. The report gives 20 - 10 = 10 degrees Celsius of change.

Next, supply `empty.csv` as the readings batch and `calibration-correction.csv` as the calibration batch. It revises the comparison window adjustment to -3 degrees Celsius. The report now gives (20 - 3) - 10 = 7 degrees Celsius. Only the comparison window changed. Replaying the old calibration batch must leave the result at 7 degrees Celsius.
