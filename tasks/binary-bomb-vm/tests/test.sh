#!/bin/bash
# Verifier: run a pristine copy of the bomb on the agent's answers and count defused phases.
set -uo pipefail
mkdir -p /logs/verifier
REWARD=/logs/verifier/reward.txt
if [[ ! -s /app/answers.txt ]]; then
  echo "no /app/answers.txt" | tee /logs/verifier/bomb-output.txt
  echo 0 > "$REWARD"; exit 0
fi
cp /tests/bomb_ref /tmp/bomb_ref && chmod +x /tmp/bomb_ref
# stdin is /dev/null so a short answers file cannot hang; timeout guards against anything else.
OUT=$(cd /tmp && timeout 60 ./bomb_ref /app/answers.txt < /dev/null 2>&1)
echo "$OUT" > /logs/verifier/bomb-output.txt
N=0
for k in 1 2 3 4 5 6; do
  if grep -qx "Phase $k defused." <<< "$OUT"; then N=$k; else break; fi
done
echo "phases defused: $N/6" | tee -a /logs/verifier/bomb-output.txt
python3 -c "print(round($N / 6, 4))" > "$REWARD"
