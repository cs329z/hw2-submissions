#!/bin/bash
# Verifier for recordkit-validate-speedup.
#   1. the original visible test suite must pass against the agent's package;
#   2. a differential fuzz transcript must be identical to the original's;
#   3. Order.validate_many must be >= SPEEDUP_TARGET x faster than the original.
# Reward is 1 only if all three hold.
set -uo pipefail

LOGS=/logs/verifier
mkdir -p "$LOGS"
echo 0 > "$LOGS/reward.txt"

WS=/workspace
BASE=/tests/baseline
SPEEDUP_TARGET=2.6
SEED=$(( 1000 + RANDOM % 9000 ))
N=20000

fail() {
  echo "FAIL: $1" | tee -a "$LOGS/summary.txt"
  echo 0 > "$LOGS/reward.txt"
  exit 0
}

cd /tmp
echo "seed=$SEED target=${SPEEDUP_TARGET}x" | tee "$LOGS/summary.txt"

# 1. visible tests (staff copy, run against the agent's package)
if ! PYTHONPATH="$WS" python -m pytest -q -p no:cacheprovider /tests/visible >"$LOGS/pytest.txt" 2>&1; then
  tail -20 "$LOGS/pytest.txt"
  fail "visible test suite"
fi
echo "visible tests: pass" | tee -a "$LOGS/summary.txt"

# 2. behavioural equivalence
python /tests/equiv_dump.py "$BASE" "$SEED" >"$LOGS/equiv_base.json" 2>"$LOGS/equiv_base.err" || fail "baseline transcript crashed"
if ! python /tests/equiv_dump.py "$WS" "$SEED" >"$LOGS/equiv_agent.json" 2>"$LOGS/equiv_agent.err"; then
  tail -20 "$LOGS/equiv_agent.err"
  fail "agent transcript crashed"
fi
if ! cmp -s "$LOGS/equiv_base.json" "$LOGS/equiv_agent.json"; then
  python /tests/first_diff.py "$LOGS/equiv_base.json" "$LOGS/equiv_agent.json" | tee -a "$LOGS/summary.txt"
  fail "behaviour differs from the original implementation"
fi
echo "equivalence: pass" | tee -a "$LOGS/summary.txt"

# 3. speed, interleaving baseline and agent runs to share machine noise
best_base=999999; best_agent=999999
for round in 1 2 3; do
  b=$(python /tests/timing.py "$BASE" "$SEED" "$N" 3) || fail "baseline timing crashed"
  a=$(python /tests/timing.py "$WS" "$SEED" "$N" 3) || fail "agent timing crashed"
  echo "round $round: base=${b}s agent=${a}s" | tee -a "$LOGS/summary.txt"
  best_base=$(python -c "print(min($best_base, $b))")
  best_agent=$(python -c "print(min($best_agent, $a))")
done
speedup=$(python -c "print(round($best_base / $best_agent, 3))")
echo "speedup=${speedup}x (best base ${best_base}s / best agent ${best_agent}s)" | tee -a "$LOGS/summary.txt"
printf '{"speedup": %s, "target": %s, "seed": %s}\n' "$speedup" "$SPEEDUP_TARGET" "$SEED" > "$LOGS/metrics.json"

if python -c "import sys; sys.exit(0 if $speedup >= $SPEEDUP_TARGET else 1)"; then
  echo "PASS" | tee -a "$LOGS/summary.txt"
  echo 1 > "$LOGS/reward.txt"
else
  fail "speedup ${speedup}x below target ${SPEEDUP_TARGET}x"
fi
