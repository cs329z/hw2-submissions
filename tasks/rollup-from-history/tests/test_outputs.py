# Runs /app/rollup.py on 12 held-out nights and compares its stdout with the reports the legacy
# program printed for them. held_out.json was recorded from the program in environment/rollup.c.
import json
import subprocess
import sys

nights = json.load(open("/tests/held_out.json"))
failed = 0
for name, night in nights.items():
    with open("/tmp/orders.txt", "w", newline="") as f:
        f.write(night["log"])
    run = subprocess.run([sys.executable, "/app/rollup.py", "/tmp/orders.txt"], capture_output=True, timeout=20)
    got, want = run.stdout.decode(errors="replace"), night["report"]
    ok = run.returncode == 0 and got == want
    print("PASS" if ok else "FAIL", name)
    if not ok:
        failed += 1
        wrong = [(w, g) for w, g in zip(want.splitlines(), got.splitlines()) if w != g]
        print("  %d of %d expected lines differ; exit status %d" % (len(wrong) + abs(want.count("\n") - got.count("\n")), want.count("\n"), run.returncode))
        for w, g in wrong[:3]:
            print("  expected:", repr(w)[:200])
            print("  got:     ", repr(g)[:200])
        print(run.stderr.decode(errors="replace")[-300:], end="")
print(f"{len(nights) - failed}/{len(nights)} held-out nights match")
sys.exit(1 if failed else 0)
