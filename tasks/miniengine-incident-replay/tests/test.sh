#!/bin/bash
set -uo pipefail
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
if python /tests/test_outputs.py --candidate /app --report /logs/verifier/metrics.json; then
    echo 1 > /logs/verifier/reward.txt
fi
