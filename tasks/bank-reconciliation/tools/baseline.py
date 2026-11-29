"""Record which outcomes the shipped (buggy) /app/reconcile.py gets wrong on each hidden month.

Run from the repo root after (re)generating the data or editing the legacy script:
    python3 tasks/bank-reconciliation/tools/baseline.py

Writes tests/hidden/<month>/legacy_wrong.json, the list of outcome keys (see
tests/grade.py:outcomes) on which the starting script disagrees with expected.json. The
verifier scores progress on exactly these items, so the starting state scores 0.
"""

import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("grade", TASK / "tests" / "grade.py")
grade = importlib.util.module_from_spec(spec)
spec.loader.exec_module(grade)

for month in sorted((TASK / "tests" / "hidden").iterdir()):
    lids, bids = grade.ids(month)
    want = grade.outcomes(json.loads((month / "expected.json").read_text()), lids, bids)
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "out.json"
        try:
            subprocess.run([sys.executable, str(TASK / "environment" / "app" / "reconcile.py")]
                           + [x for k, fn in zip(("ledger", "bank", "rates", "holidays"), grade.INPUTS)
                              for x in (f"--{k}", str(month / fn))] + ["--out", str(out)],
                           check=True, timeout=grade.TIME_LIMIT)
            have = grade.outcomes(json.loads(out.read_text()), lids, bids)
        except subprocess.TimeoutExpired:
            have = {}  # the starting script cannot finish this month at all: every outcome is wrong
    wrong = sorted(k for k in want if have.get(k) != want[k])
    (month / "legacy_wrong.json").write_text(json.dumps(wrong, indent=1) + "\n")
    print(f"{month.name}: legacy script wrong on {len(wrong)} of {len(want)} outcomes")
