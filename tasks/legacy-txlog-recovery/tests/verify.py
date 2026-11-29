"""Verifier for legacy-txlog-recovery. Reward 1 iff (a) all four pending logs are converted exactly and
(b) the agent's /app/convert.py reproduces the hidden ground truth on 15 freshly generated logs."""
import csv, io, os, subprocess, sys, tempfile
sys.path.insert(0, "/tests")
from txlog_gen import make_log, HEADER

def parse(text):
    return [row for row in csv.reader(io.StringIO(text))]

def compare(label, got_text, exp_rows):
    try:
        got = parse(got_text)
    except Exception as e:
        print(f"[FAIL] {label}: unparseable CSV ({e})"); return False
    exp = [HEADER] + exp_rows
    if got == exp:
        print(f"[PASS] {label}"); return True
    n_bad = sum(1 for a, b in zip(got, exp) if a != b) + abs(len(got) - len(exp))
    first = next((i for i, (a, b) in enumerate(zip(got, exp)) if a != b), min(len(got), len(exp)))
    print(f"[FAIL] {label}: {n_bad} row(s) differ (got {len(got)} rows, expected {len(exp)}); first diff at row {first}")
    if first < len(exp):
        print(f"        expected: {exp[first]}")
    if first < len(got):
        print(f"        got:      {got[first]}")
    return False

ok_pending = 0
for name in ["reg04", "reg05", "reg06", "reg07"]:
    exp = parse(open(f"/tests/expected/{name}.csv", encoding="utf-8").read())[1:]
    path = f"/app/out/{name}.csv"
    if not os.path.isfile(path):
        print(f"[FAIL] pending {name}: {path} missing"); continue
    ok_pending += compare(f"pending {name}", open(path, encoding="utf-8", errors="replace").read(), exp)

ok_fresh, N = 0, 15
if not os.path.isfile("/app/convert.py"):
    print("[FAIL] /app/convert.py missing")
else:
    with tempfile.TemporaryDirectory() as d:
        for i in range(N):
            data, exp = make_log(seed=7_000 + i * 31, n_sales=[20, 60, 120][i % 3], extended=True)
            src, dst = os.path.join(d, f"fresh{i}.txl"), os.path.join(d, f"fresh{i}.csv")
            open(src, "wb").write(data)
            try:
                p = subprocess.run(["python3", "/app/convert.py", src, dst], capture_output=True, text=True, timeout=60)
            except subprocess.TimeoutExpired:
                print(f"[FAIL] fresh{i}: timeout"); continue
            if p.returncode != 0 or not os.path.isfile(dst):
                print(f"[FAIL] fresh{i}: exit {p.returncode}: {p.stderr.strip()[-300:]}"); continue
            ok_fresh += compare(f"fresh{i}", open(dst, encoding="utf-8", errors="replace").read(), exp)

print(f"pending correct: {ok_pending}/4; fresh correct: {ok_fresh}/{N}")
sys.exit(0 if (ok_pending == 4 and ok_fresh == N) else 1)
