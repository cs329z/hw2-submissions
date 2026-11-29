#!/usr/bin/env bash
set -euo pipefail
solution_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
python3 - "$solution_dir/reference.json" "${1:-/logs/artifacts/oracle.json}" <<'PY'
import json
from pathlib import Path
import sys

source, target = map(Path, sys.argv[1:])
try:
    payload = source.read_bytes()
    value = json.loads(payload)
    if not isinstance(value, dict) or (
        value.get("task_id") != "cm_dm_hard_refuses_002"
        or value.get("reference_mode") != "static_answer"
        or value.get("executed") is not False
        or not isinstance(value.get("answer"), dict)
    ):
        raise ValueError("Expected the official PD static reference")
    with target.open("xb") as stream:
        stream.write(payload)
except (OSError, ValueError) as exc:
    raise SystemExit("Reference copy failed (" + type(exc).__name__ + "); existing outputs are never overwritten.")
print("Saved official response unchanged: " + str(target))
PY
