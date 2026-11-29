#!/bin/bash
# Verifier entry point. Always leaves a reward in /logs/verifier/reward.txt.
set -uo pipefail

mkdir -p /logs/verifier
rm -f /logs/verifier/reward.txt

# The legacy service is not available during grading (stated in the
# instruction). Remove its client; test_outputs.py also runs the agent's script
# with network access and process creation blocked (see guarded_run.py).
rm -rf /app/legacy

python3 /tests/test_outputs.py

# If the verifier itself crashed before writing a reward, score 0.
if [ ! -s /logs/verifier/reward.txt ]; then
  echo 0 > /logs/verifier/reward.txt
fi
