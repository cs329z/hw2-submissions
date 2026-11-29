#!/bin/bash
# Verifier entry point: reward 1 only if every hidden check passes.
set -uo pipefail

# The port is graded without the legacy tool present.
rm -rf /opt/legacy /usr/local/bin/legacy-billing

cd /tests
if python -m pytest -rA -p no:cacheprovider test_port.py; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
