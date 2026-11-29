#!/bin/bash
# Verifier entry point: power-loss-test /app/kv.py on hidden workloads; writes /logs/verifier/reward.txt.
set -uo pipefail
mkdir -p /logs/verifier
python3 /tests/verify.py
[ -s /logs/verifier/reward.txt ] || echo 0 > /logs/verifier/reward.txt
