#!/bin/bash
# Verifier entry point: compares /app/tally.py against the reference binary's
# recorded behavior on every hidden case. Writes /logs/verifier/reward.txt.
set -uo pipefail
mkdir -p /logs/verifier
/usr/local/bin/python3 /tests/run_tests.py || echo 0 > /logs/verifier/reward.txt
