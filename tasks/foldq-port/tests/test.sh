#!/bin/bash
set -uo pipefail

mkdir -p /logs/verifier
python3 /tests/grade.py
status=$?
if [ "$status" -ne 0 ]; then
  echo 0 > /logs/verifier/reward.txt
fi
exit 0
