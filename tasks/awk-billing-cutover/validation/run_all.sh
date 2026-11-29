#!/bin/bash
# Reproduce the mutant, corrected-port and fuzzing claims in report.pdf against the final task
# (needs Docker; about 2 minutes once the task image is built).
#   1. oracle (solution/nightly.py) scores 1, the no-op agent scores 0
#   2. every port in mutants/ (21 single-fault mutants, sample_only, 2 cheats) scores 0
#   3. Gemini attempts 2 and 3, with their number-output / comparison code corrected (corrected_ports/*.diff), score 1
#   4. the oracle and corrected attempt 2 match gawk byte for byte on random nights (fuzz.py)
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
TASK=$(dirname "$HERE")
IMG=${IMG:-awk-billing-cutover:validation}
export IMG
docker build -q -t "$IMG" "$TASK/environment" >/dev/null
work=$(mktemp -d)

echo "== 1. oracle and no-op"
"$HERE/run_port.sh" "$TASK/solution/nightly.py" oracle
"$HERE/run_port.sh" NONE no-op

echo "== 2. mutants (each must score 0)"
for m in "$HERE"/mutants/*.py; do "$HERE/run_port.sh" "$m"; done

echo "== 3. corrected Gemini ports (each must score 1)"
G="$TASK/artifacts/awk-billing-cutover-gemini"
for t in attempt2_PRv2sYx attempt3_Tp2S256; do
  trial=${t#*_}
  patch -s -o "$work/$t.py" "$G/awk-billing-cutover__$trial/artifacts/app/port/nightly.py" "$HERE/corrected_ports/$t.diff"
  "$HERE/run_port.sh" "$work/$t.py" "$t-corrected"
done

echo "== 4. differential fuzzing against gawk (failing must be 0)"
fuzz() {  # <port inside container> <nights> <first seed> [docker -e flag]
  docker run --rm -v "$TASK":/task:ro -v "$HERE":/v:ro -v "$work":/w:ro -e JOBS=8 ${4:+-e $4} "$IMG" \
    python3 /v/fuzz.py "$1" "$2" "$3" full | tail -1
}
echo "oracle, general:           $(fuzz /task/solution/nightly.py 500 200000)"
echo "oracle, around Nov change:  $(fuzz /task/solution/nightly.py 150 300000 NOV=1)"
echo "oracle, around Mar change:  $(fuzz /task/solution/nightly.py 150 400000 MAR=1)"
echo "attempt 2 corrected, general:           $(fuzz /w/attempt2_PRv2sYx.py 500 200000)"
echo "attempt 2 corrected, around Nov change:  $(fuzz /w/attempt2_PRv2sYx.py 150 300000 NOV=1)"
rm -rf "$work"
