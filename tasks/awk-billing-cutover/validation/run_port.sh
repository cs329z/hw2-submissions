#!/bin/bash
# Run one candidate port through this task's real verifier (tests/test.sh), the way Harbor does:
# a container running `sh -c "sleep infinity"`, the port installed at /app/port/nightly.py,
# then tests/ copied to /tests and /tests/test.sh run inside the container.
#
# usage: validation/run_port.sh <port.py | NONE> [label]      (needs Docker; NONE = no-op agent)
# Prints "<label> reward=<0|1> <verifier summary line>".
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
TASK=$(dirname "$HERE")
IMG=${IMG:-awk-billing-cutover:validation}
port=$1
label=${2:-$(basename "$port" .py)}

docker image inspect "$IMG" >/dev/null 2>&1 || docker build -q -t "$IMG" "$TASK/environment" >/dev/null

out=$(mktemp -d)
name="awk-validate-$$-$RANDOM"
mounts=(-v "$TASK/tests":/src/tests:ro -v "$out":/logs/verifier)
install=":"
if [ "$port" != NONE ]; then
  mounts+=(-v "$(cd "$(dirname "$port")" && pwd)/$(basename "$port")":/src/port.py:ro)
  install="cp /src/port.py /app/port/nightly.py"
fi

docker run -d --rm --name "$name" "${mounts[@]}" "$IMG" sh -c "sleep infinity" >/dev/null
until [ "$(docker inspect -f '{{.State.Running}}' "$name" 2>/dev/null)" = true ]; do sleep 1; done
docker exec "$name" bash -c "$install" >/dev/null 2>&1
docker exec "$name" bash -c "cp -r /src/tests /tests && /tests/test.sh > /logs/verifier/test-stdout.txt 2>&1"
docker kill "$name" >/dev/null 2>&1

echo "$label reward=$(cat "$out/reward.txt" 2>/dev/null || echo missing) $(grep -E 'nights identical|^FAIL' "$out/test-stdout.txt" | head -1)"
rm -rf "$out"
