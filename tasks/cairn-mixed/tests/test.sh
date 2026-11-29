#!/bin/bash
set -uo pipefail
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
if python3 /tests/test_outputs.py --package-root /app --json-output /logs/verifier/details.json; then
    echo 1 > /logs/verifier/reward.txt
fi
