#!/bin/sh
set -eu
mkdir -p /logs/verifier
chmod 700 /tests
if [ -d /solution ]; then chmod 700 /solution; fi
set +e
python -I -B /tests/judge.py /app/attribution.delivery
rc=$?
set -e
case "$rc" in
  0) echo 1 > /logs/verifier/reward.txt ;;
  1) echo 0 > /logs/verifier/reward.txt ;;
  *) exit "$rc" ;;
esac

