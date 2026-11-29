#!/bin/bash
# Reference solution: install the auditor as /app/audit.py and run it on the delivered data.
set -euo pipefail
cp /solution/audit.py /app/audit.py
python /app/audit.py --train /app/data/train.npz --test /app/data/test.npz --out /app/audit.json
