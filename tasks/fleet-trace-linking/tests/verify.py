"""Score /app/van_trace.json against the van's true reports (precision and recall >= 0.97)."""

import json
import sys
from pathlib import Path

THRESHOLD = 0.97
truth = json.loads(Path("/tests/data/truth.json").read_text())
want = set(truth["ping_ids"])
result = {"precision": 0.0, "recall": 0.0, "listed": 0, "van_reports": len(want), "error": ""}

try:
    answer = json.loads(Path("/app/van_trace.json").read_text())
    ids = answer["ping_ids"]
    if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
        raise ValueError("ping_ids must be a list of strings")
    got = set(ids)
    tp = len(got & want)
    result.update(listed=len(got), precision=tp / len(got) if got else 0.0, recall=tp / len(want))
except Exception as exc:  # noqa: BLE001
    result["error"] = f"{type(exc).__name__}: {exc}"

passed = result["precision"] >= THRESHOLD and result["recall"] >= THRESHOLD
result["passed"] = passed
Path("/logs/verifier").mkdir(parents=True, exist_ok=True)
Path("/logs/verifier/results.json").write_text(json.dumps(result, indent=1))
print(json.dumps(result))
sys.exit(0 if passed else 1)
