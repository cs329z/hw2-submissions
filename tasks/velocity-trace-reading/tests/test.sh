#!/bin/bash
set -uo pipefail
mkdir -p /logs/verifier
# Keep a copy of the agent's answers with the verifier logs, so a failed attempt can be inspected point by point.
cp -r /app/output /logs/verifier/agent_output 2>/dev/null || true
# score.py writes reward.txt itself (1 if every chart passes, else 0); this fallback covers a crash.
if ! python /tests/score.py; then
  [ -s /logs/verifier/reward.txt ] || echo 0 > /logs/verifier/reward.txt
fi
