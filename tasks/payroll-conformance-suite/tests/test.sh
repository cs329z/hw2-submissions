#!/bin/bash
set -uo pipefail

mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
# keep a copy of the submitted suite next to the verifier log
cp /app/tests/test_conformance.py /logs/verifier/submitted_test_conformance.py 2>/dev/null || true

if python3 /tests/verify.py 2>&1 | tee /logs/verifier/details.txt; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
