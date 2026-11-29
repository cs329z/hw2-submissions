#!/bin/bash
set -uo pipefail

mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
cd /tmp
python /tests/verify.py /app/timeline.csv
