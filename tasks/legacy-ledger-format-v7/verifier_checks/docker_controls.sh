#!/bin/bash
# Score every verifier control inside the real task image, the way Harbor grades:
# the candidate is copied to /app/parse_ledger.py, tests/ is mounted at /tests,
# and /tests/test.sh writes /logs/verifier/reward.txt.
# Run python3 verifier_checks/make_controls.py first (it builds negative/).
# Usage (from the task root): bash verifier_checks/docker_controls.sh
set -uo pipefail
cd "$(dirname "$0")/.."
IMAGE=legacy-ledger-format-v7:controls
docker build -q -t "$IMAGE" environment >/dev/null || exit 1
OUT=verifier_checks/docker_control_results.txt
: > "$OUT"
ok=1
run() {  # kind file expected_reward
  local logs reward passed
  logs=$(mktemp -d)
  docker run --rm --network none \
    -v "$PWD/tests:/tests:ro" -v "$PWD/$2:/candidate.py:ro" -v "$logs:/logs/verifier" \
    "$IMAGE" bash -c "cp /candidate.py /app/parse_ledger.py && bash /tests/test.sh" >/dev/null 2>&1
  reward=$(cat "$logs/reward.txt" 2>/dev/null || echo missing)
  passed=$(python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print(f\"{d['passed']}/{d['total']}\")" \
           "$logs/scenario_results.json" 2>/dev/null || echo "?")
  rm -rf "$logs"
  local verdict=OK
  [ "$reward" = "$3" ] || { verdict=UNEXPECTED; ok=0; }
  printf '%-8s %-28s reward=%s passed=%s  %s\n' "$1" "$(basename "$2" .py)" "$reward" "$passed" "$verdict" | tee -a "$OUT"
}
for f in verifier_checks/negative/*.py; do run negative "$f" 0; done
run positive solution/parse_ledger.py 1
run positive verifier_checks/positive/independent_decoder.py 1
[ $ok = 1 ] && echo "ALL AS EXPECTED" | tee -a "$OUT" || { echo "SOME UNEXPECTED" | tee -a "$OUT"; exit 1; }
