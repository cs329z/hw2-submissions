#!/bin/bash
set -euo pipefail
cp /solution/convert.py /app/convert.py
mkdir -p /app/out
for f in /app/exports/pending/*.txl; do
  python3 /app/convert.py "$f" "/app/out/$(basename "$f" .txl).csv"
done
