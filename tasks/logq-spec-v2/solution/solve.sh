#!/bin/bash
# Reference solution: replace the v1 package with the spec v2 implementation.
set -euo pipefail

rm -rf /app/logq
cp -r /solution/logq /app/logq
