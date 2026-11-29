#!/bin/bash
# Oracle: the forecasts of the author's in-house rating model for the upcoming matches.
# The model itself is proprietary and is not included (see README.md); it was run on
# exactly the files in /app/data, with ratings frozen at 30 April 2026.
set -euo pipefail
mkdir -p /app/output
cp /solution/predictions.csv /app/output/predictions.csv
