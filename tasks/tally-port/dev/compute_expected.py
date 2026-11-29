#!/usr/bin/env python3
"""Run an implementation of tally on every case and record its behavior.

    compute_expected.py CASES_IN OUT CMD...

CMD is the command to test, e.g. `/app/bin/tally` inside the task image (the
ground truth the agent can query) or `python3 environment/tally.py` locally.
OUT gets the cases with an "expected" field {stdout, stderr, status}.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path


def run_case(case, cmd):
    with tempfile.TemporaryDirectory() as tmp:
        for name, content in case["files"].items():
            path = Path(tmp, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content.encode("utf-8", "surrogateescape"))
        proc = subprocess.run(cmd + case["args"], cwd=tmp, capture_output=True, timeout=30)
    return {
        "stdout": proc.stdout.decode("utf-8"),
        "stderr": proc.stderr.decode("utf-8"),
        "status": proc.returncode,
    }


def main():
    cases_in, out, cmd = sys.argv[1], sys.argv[2], sys.argv[3:]
    cases = json.loads(Path(cases_in).read_text())
    for case in cases:
        case["expected"] = run_case(case, cmd)
    Path(out).write_text(json.dumps(cases, indent=1) + "\n")
    statuses = {}
    for case in cases:
        statuses[case["expected"]["status"]] = statuses.get(case["expected"]["status"], 0) + 1
    print(f"{len(cases)} cases, exit statuses: {statuses}")


if __name__ == "__main__":
    main()
