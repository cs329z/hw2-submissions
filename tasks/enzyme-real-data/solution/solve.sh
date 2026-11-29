#!/bin/bash
# Reference solution: the published mechanistic models of the two systems,
# written out as a self-contained model.py (the literature ceiling).
set -euo pipefail
mkdir -p /app/submission
cp /solution/reference_model.py /app/submission/model.py
python /app/check_format.py
