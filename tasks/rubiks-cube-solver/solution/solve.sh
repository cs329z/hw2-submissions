#!/bin/bash
# Oracle: a 4x4x4 reduction solver in pure Python (reduce4.py). Centers by
# Dijkstra over short center-preserving macros, a parity fix, wings by greedy
# 3-cycles, then a two-phase 3x3x3 search. Takes about 3-5 minutes.
set -euo pipefail
cd /solution
CUBE4_DIR=/app python3 reduce4.py /app/scrambles.txt /app/solutions.txt
