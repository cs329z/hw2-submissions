#!/bin/bash
# Verifier entry point: grade /app/close with the stdlib-only checks in verify.py (no network needed).
set -uo pipefail
mkdir -p /logs/verifier
python3 /tests/verify.py
if [ ! -s /logs/verifier/reward.txt ] || [ ! -s /logs/verifier/reward.json ]; then
  echo 0 > /logs/verifier/reward.txt
  echo '{"reward": 0}' > /logs/verifier/reward.json
  echo "verify.py did not finish; reward 0"
fi
exit 0
