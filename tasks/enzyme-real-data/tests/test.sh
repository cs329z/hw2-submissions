#!/bin/bash
# Harbor verifier entry point; always leaves a reward behind.
set -uo pipefail
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
# Preserve exactly what was scored, including when prediction evaluation fails.
if [ -f /app/submission/model.py ]; then
    cp /app/submission/model.py /logs/verifier/submitted_model.py
    sha256sum /logs/verifier/submitted_model.py > /logs/verifier/submitted_model.sha256
fi
# Two independent passes may each use 240 seconds, plus startup overhead.
timeout 540s python /tests/grade.py
