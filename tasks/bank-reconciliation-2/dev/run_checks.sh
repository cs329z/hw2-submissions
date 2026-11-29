#!/bin/bash
# Development check, not part of the task: run each script in dev/solutions/ through
# Harbor's oracle in place of the reference reconcile.py and print its reward.
# Files named wrong_* should get 0; correct_* should get 1. Run from the repo root.
set -uo pipefail
TASK=tasks/bank-reconciliation
JOBS=/tmp/bank-reconciliation-checks
cp "$TASK/solution/reconcile.py" /tmp/reconcile_reference.py
trap 'cp /tmp/reconcile_reference.py "$TASK/solution/reconcile.py"' EXIT  # always restore the real oracle
rm -rf "$JOBS"
for f in "$TASK"/dev/solutions/*.py; do
  name=$(basename "$f" .py)
  cp "$f" "$TASK/solution/reconcile.py"
  uv run harbor run --path "$TASK" --agent oracle --n-attempts 1 --n-concurrent 1 \
    --job-name "$name" --jobs-dir "$JOBS" --yes > /dev/null 2>&1
  reward=$(cat "$JOBS/$name"/*/verifier/reward.txt 2>/dev/null || echo "no reward (error)")
  echo "$name: reward $reward"
done
