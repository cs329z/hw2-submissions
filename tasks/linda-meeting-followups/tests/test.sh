#!/bin/bash
# Verifier entry point: deterministic grading (the reward), then an optional diagnostic LLM rubric.
set -uo pipefail
mkdir -p /logs/verifier

if ! python3 /tests/grade.py; then
  echo "grader crashed; reward 0"
  echo '{"reward": 0.0, "grader_error": 1}' > /logs/verifier/reward.json
  echo 0 > /logs/verifier/reward.txt
fi

# Diagnostic only: adds judge_* metrics to reward.json when an API key is available. Never changes "reward".
if [ -n "${OPENROUTER_API_KEY:-}" ] && [ -f /tests/judge.py ]; then
  timeout 240 python3 /tests/judge.py || echo "judge skipped (error or timeout)"
fi
exit 0
