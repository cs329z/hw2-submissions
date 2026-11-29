"""Build-time check: the legacy scorer must reproduce the reference outputs exactly.

Usage: python3 selftest.py <command...> <selftest dir>"""

import json
import os
import subprocess
import sys
import tempfile

command, root = sys.argv[1:-1], sys.argv[-1]
bad = 0
for name in sorted(os.listdir(os.path.join(root, "expected"))):
    dataset = name[:-5]
    data = os.path.join(root, "data", dataset)
    with open(os.path.join(root, "expected", name)) as handle:
        want = json.load(handle)
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "out.json")
        subprocess.run(command + ["--data", data, "--out", out], check=True, capture_output=True)
        with open(out) as handle:
            got = json.load(handle)
    def flat(r):
        return {(p, "q", q, k): v for p, e in r.items() for q, d in e["questions"].items() for k, v in d.items()} | \
               {(p, "t", t): v for p, e in r.items() for t, v in e["tasks"].items()}
    fw, fg = flat(want), flat(got)
    ok = fw.keys() == fg.keys() and all(abs(fw[k] - fg[k]) <= 1e-9 for k in fw)
    print(f"selftest {dataset}: {'ok' if ok else 'MISMATCH'}")
    bad += not ok
sys.exit(1 if bad else 0)
