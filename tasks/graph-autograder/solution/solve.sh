#!/bin/bash
# Oracle: replace the buggy autograder modules with fixed versions (see oracle.patch).
set -euo pipefail

cp /solution/fixed/loader.py /solution/fixed/runner.py \
   /solution/fixed/reference.py /solution/fixed/checker.py /app/autograder/
python3 -m autograder --help > /dev/null
