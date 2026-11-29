#!/bin/bash
set -uo pipefail
mkdir -p /logs/verifier
export PYTHONPATH=/app
if python /tests/test_ledger.py; then
    echo 1 > /logs/verifier/reward.txt
else
    echo 0 > /logs/verifier/reward.txt
fi
