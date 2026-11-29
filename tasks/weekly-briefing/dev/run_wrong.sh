#!/bin/bash
# Runs each wrong solution as the oracle on a scratch copy of the task; each should get reward 0.
set -uo pipefail
cd "$(dirname "$0")/../../.."
T=weekly-briefing
python3 tasks/$T/dev/make_wrong_solutions.py
for w in tasks/$T/dev/wrong/*/; do
  n=$(basename $w); tmp=$(mktemp -d)/$T
  cp -R tasks/$T $tmp && rm -rf $tmp/artifacts && cp $w/solve.sh $tmp/solution/solve.sh
  uv run harbor run --path $tmp --agent oracle --job-name wrong-$n --jobs-dir tasks/$T/artifacts/wrong --yes >/dev/null 2>&1
  echo "== $n: reward $(cat tasks/$T/artifacts/wrong/wrong-$n/*/verifier/reward.txt)"
  grep FAIL tasks/$T/artifacts/wrong/wrong-$n/*/verifier/test-stdout.txt | cut -c1-150
done
