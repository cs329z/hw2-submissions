#!/bin/bash
set -euo pipefail
cp /solution/node.py /app/quorum/node.py
cd /app
python -m unittest discover -s tests_public -v
