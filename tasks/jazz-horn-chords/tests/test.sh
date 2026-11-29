#!/bin/bash
set -uo pipefail

python3 /tests/verifier.py \
  --pred /app/chords.json \
  --gt /tests/ground_truth.json \
  --reward-file /logs/verifier/reward.txt || true
