#!/bin/bash
set -uo pipefail

mkdir -p /logs/verifier
if ! python /tests/check_quotes.py; then
  echo "verifier crashed" >&2
  echo 0 > /logs/verifier/reward.txt
fi
