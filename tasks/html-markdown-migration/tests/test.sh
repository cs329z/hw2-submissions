#!/bin/bash
set -uo pipefail
mkdir -p /logs/verifier
chmod 700 /logs/verifier /tests
echo 0 > /logs/verifier/reward.txt
if HTML_MIGRATION_APP_DIR=/app/submission HTML_MIGRATION_RESULTS_PATH=/logs/verifier/details.json python /tests/test_outputs.py; then
    echo 1 > /logs/verifier/reward.txt
fi
