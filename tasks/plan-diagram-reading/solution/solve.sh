#!/bin/bash
# Reference solution: read the boxes and arrows from the pixels of the diagram
# (see solve.py) and write /app/output/prerequisites.csv.
set -euo pipefail
python "$(dirname "$0")/solve.py" /app/plan /app/output/prerequisites.csv
