#!/bin/bash
# Run the adversarial checks against freshly built containers (from the repo root):
#   bash tasks/rednote-trip-planner/dev/redteam.sh
set -u
TASK="$(cd "$(dirname "$0")/.." && pwd)"
docker build -q -t rn-api "$TASK/environment/api" > /dev/null
docker build -q -t rn-main "$TASK/environment" > /dev/null
docker network create rn-net > /dev/null 2>&1 || true
status=0
for mode in probes e2e-0 e2e-1 e2e-2; do
  docker rm -f api > /dev/null 2>&1 || true
  docker run -d --rm --name api --network rn-net rn-api > /dev/null
  sleep 2
  echo "=== $mode"
  docker run --rm --network rn-net -v "$TASK:/redteam:ro" rn-main python3 /redteam/dev/redteam.py "$mode" || status=1
done
docker rm -f api > /dev/null 2>&1 || true
docker network rm rn-net > /dev/null 2>&1 || true
exit $status
