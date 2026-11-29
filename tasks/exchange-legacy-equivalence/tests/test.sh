#!/bin/bash
# Verifier entry point: runs the conformance suite against /app/harborx and writes the reward.
set -uo pipefail

mkdir -p /logs/verifier
if python -B /tests/test_outputs.py; then
    echo 1 > /logs/verifier/reward.txt
else
    echo 0 > /logs/verifier/reward.txt
fi
