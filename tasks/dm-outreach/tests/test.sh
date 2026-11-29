#!/bin/sh
set -eu
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
KIND=$(cat /tmp/pd-outreach-kind)
export CHI_BENCH_OUTREACH_ALLOW_JUDGE=$(cat /tmp/pd-outreach-judge-allowed)
python "$SCRIPT_DIR/outreach.py" verify --kind "$KIND" \
  --input /logs/artifacts/oracle.json \
  --expectations "$SCRIPT_DIR/expectations.json" \
  --instruction "/tmp/pd-outreach-instruction.md" \
  --fixed-chart /agent-assets/chart_review.json \
  --output /logs/verifier
