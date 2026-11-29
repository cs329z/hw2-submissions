#!/bin/bash
# test_outputs.py writes reward.txt and details.json itself; fall back to 0 if it crashes.
set -uo pipefail
mkdir -p /logs/verifier/submitted
for d in /app/scores/*/; do
  n=$(basename "$d")
  [ -f "$d/corrected.musicxml" ] && cp "$d/corrected.musicxml" "/logs/verifier/submitted/$n.musicxml"
done
python /tests/test_outputs.py || echo 0 > /logs/verifier/reward.txt
