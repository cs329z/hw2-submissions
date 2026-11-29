"""Score an extractor on the task's hidden set with the grader's rules. Usage: score_hidden.py EXTRACT TASK_DIR"""
import json, subprocess, sys
sys.path.insert(0, sys.argv[2] + "/tests")
from grade import FIELDS, correct, parse_stdout
key = json.load(open(sys.argv[2] + "/tests/answers.json"))
ok = 0; per = {f: 0 for f in FIELDS}; perfect = 0
for name in sorted(key):
    p = subprocess.run([sys.executable, sys.argv[1], f"{sys.argv[2]}/tests/hidden/{name}"], capture_output=True, text=True, timeout=120)
    try:
        out = parse_stdout(p.stdout)
    except Exception:
        out = {}
    n = sum(correct(f, out.get(f), key[name]["values"][f], key[name]["tolerance"].get(f, 0)) for f in FIELDS)
    for f in FIELDS:
        per[f] += correct(f, out.get(f), key[name]["values"][f], key[name]["tolerance"].get(f, 0))
    ok += n; perfect += n == 10
    print(name, n)
print("per field", per)
print(f"reward {ok/240:.4f}  perfect filings {perfect}/24")
