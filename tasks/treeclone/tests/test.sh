#!/bin/bash
set -uo pipefail

# reward is 1 only if all four hidden models are cloned exactly
if timeout 2700 python /tests/check_clone.py; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
