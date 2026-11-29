"""Score an extractor on a folder of filings against an answer key. Usage: score.py EXTRACT DIR KEY [files...]"""
import json, subprocess, sys
ex, d, key = sys.argv[1:4]
truth = json.load(open(key))
only = sys.argv[4:]
tot = ok = 0
for fn, t in sorted(truth.items()):
    if only and fn not in only:
        continue
    try:
        p = subprocess.run([sys.executable, ex, f"{d}/{fn}"], capture_output=True, text=True, timeout=120)
        pred = json.loads(p.stdout)
    except Exception as e:
        pred = {}
        print(fn, "CRASH", (p.stderr or str(e))[-300:])
    bad = []
    for f, v in t["values"].items():
        tot += 1
        pv = pred.get(f)
        if f == "period_end":
            good = pv == v
        else:
            good = isinstance(pv, (int, float)) and abs(pv - v) <= max(t["tolerance"].get(f, 0), 1e-4 * abs(v)) + 1e-6
        ok += good
        if not good:
            bad.append(f"{f}: got {pv} want {v}")
    if bad:
        print(fn, "; ".join(bad))
print(f"{ok}/{tot} = {ok/tot:.3f}")
