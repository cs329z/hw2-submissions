#!/bin/bash
# Verifier entry point for the mangle-archive-codec task.
#
# The reference implementation is removed before anything is graded: a wrapper
# around /app/ref/mangle must not be able to pass.
set -uo pipefail

rm -rf /app/ref

mkdir -p /logs/verifier
python3 /tests/test_outputs.py /logs/verifier/reward.txt

# test_outputs.py always writes a reward; this is only a safety net.
if [ ! -s /logs/verifier/reward.txt ]; then
  echo 0 > /logs/verifier/reward.txt
fi

cat /logs/verifier/reward.txt
exit 0
