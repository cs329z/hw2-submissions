#!/bin/bash
# Verifier entry point: reward is the fraction of hidden datasets whose
# output matches the expected output exactly (0 / 0.25 / 0.5 / 0.75 / 1).
set -uo pipefail

mkdir -p /logs/verifier
out="$(python /tests/test_outputs.py 2>&1)"
echo "$out"
if [[ "$out" =~ ([0-9]+)/([0-9]+)[[:space:]]hidden[[:space:]]datasets[[:space:]]match ]]; then
  n="${BASH_REMATCH[1]}"
  m="${BASH_REMATCH[2]}"
  python3 -c "n=$n; m=$m; print(1 if n == m else (0 if n == 0 else n / m))" > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
