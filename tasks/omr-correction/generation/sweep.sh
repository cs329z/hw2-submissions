#!/bin/bash
# Try several degrade settings for one score and print homr's wrong measures.
#   bash generation/sweep.sh <name> "<args 1>" "<args 2>" ...
# Leaves the task assets at the LAST setting tried; re-run generate.sh after.
set -uo pipefail
GEN="$(cd "$(dirname "$0")" && pwd)"
TASK="$(dirname "$GEN")"
NAME="$1"; shift
for X in "$@"; do
  echo "### $NAME $X"
  EXTRA="$X" bash "$GEN/generate.sh" "$NAME" 2>&1 | grep -E "homr wrong|rror|staffs"
  python3 "$TASK/tests/test_outputs.py" --score "$NAME" "$TASK/environment/scores/$NAME/homr_output.musicxml" \
    | python3 -c "
import json, sys
d = json.load(sys.stdin)
for w in d.get('wrong_measures', []):
    print('  m%d want %s' % (w['measure_index'], w['expected']))
    print('      got  %s' % w['got'])"
  grep -o '<sign>[A-Z]</sign>' "$TASK/environment/scores/$NAME/homr_output.musicxml" | sort | uniq -c | tr '\n' ' '; echo
done
