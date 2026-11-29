#!/bin/bash
# Install the reference controller and check it on random scenarios.
set -euo pipefail
cp /solution/controller.py /app/controller.py
cd /app
python3 evaluate.py --random 300 --seed 1 -q
