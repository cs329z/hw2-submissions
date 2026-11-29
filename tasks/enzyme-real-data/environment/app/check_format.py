#!/usr/bin/env python3
"""Check that /app/submission/model.py is well formed (format only).

    python /app/check_format.py

Confirms model.py imports in isolation, defines predict(system, run, channel, time),
returns finite numbers for sample requests beyond the visible data, and is
deterministic. It says nothing about accuracy.
"""
import csv
import json
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

SUB = Path("/app/submission")
DATA = Path("/app/data")

RUNNER = r'''
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
for n in ("numpy", "scipy", "scipy.optimize", "scipy.special", "scipy.linalg",
          "scipy.integrate", "scipy.interpolate", "scipy.stats"):
    try:
        __import__(n)
    except ImportError:
        pass
BLOCKED = ("/app", "/tests", "/logs")
def audit(event, args):
    if event in ("socket.connect", "socket.bind", "socket.getaddrinfo", "socket.gethostbyname",
                 "urllib.Request", "ftplib.connect"):
        raise RuntimeError("network access (%s)" % event)
    if event in ("subprocess.Popen", "os.system", "os.exec", "os.spawn", "os.posix_spawn",
                 "os.fork", "os.forkpty"):
        raise RuntimeError("started a process (%s)" % event)
    if event in ("open", "os.open") and args:
        raw = args[0]
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8", "replace")
        if isinstance(raw, str):
            try:
                r = str(Path(raw).resolve())
            except (OSError, ValueError):
                r = raw
            for root in BLOCKED:
                if r == root or r.startswith(root + "/"):
                    raise RuntimeError("read %r" % r)
grid = json.loads(Path(sys.argv[1]).read_text()); out = Path(sys.argv[2])
real, sys.stdout = sys.stdout, sys.stderr
try:
    sys.addaudithook(audit)
    try:
        import model
    except BaseException as e:
        out.write_text(json.dumps({"status": "import_error", "detail": "%s: %s" % (type(e).__name__, e)}))
    else:
        p = getattr(model, "predict", None)
        if not callable(p):
            out.write_text(json.dumps({"status": "no_predict"}))
        else:
            try:
                vals = [float(p(*row)) for row in grid]
            except BaseException as e:
                out.write_text(json.dumps({"status": "call_error", "detail": "%s: %s" % (type(e).__name__, e)}))
            else:
                out.write_text(json.dumps({"status": "ok", "predictions": vals}))
finally:
    sys.stdout = real
'''


def sample_requests():
    rows = []
    for system in ("system_1", "system_2"):
        last = defaultdict(float)
        for r in csv.DictReader(open(DATA / f"{system}.csv")):
            key = (r["run"], r["channel"])
            last[key] = max(last[key], float(r["time"]))
        for (run, channel), t in sorted(last.items())[:4]:
            rows.append([system, run, channel, t * 1.5 + 1.0])
    return rows


def evaluate(work, tag, grid):
    run = work / tag
    run.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SUB / "model.py", run / "model.py")
    (run / "runner.py").write_text(RUNNER, encoding="utf-8")
    (run / "grid.json").write_text(json.dumps(grid))
    try:
        done = subprocess.run([sys.executable, "-I", "runner.py", "grid.json", "out.json"],
                              cwd=run, text=True, capture_output=True, timeout=240)
    except subprocess.TimeoutExpired:
        return {"status": "timeout"}
    if not (run / "out.json").is_file():
        return {"status": "crashed", "detail": (done.stderr or "").strip()[-400:]}
    return json.loads((run / "out.json").read_text())


def main():
    print("Checking /app/submission/model.py ...")
    problems = []
    if not (SUB / "model.py").is_file():
        problems.append(f"{SUB / 'model.py'} does not exist")
    else:
        grid = sample_requests()
        with tempfile.TemporaryDirectory(prefix="check-format-") as tmp:
            first = evaluate(Path(tmp), "pass1", grid)
            if first.get("status") != "ok":
                problems.append(f"model.py could not be evaluated ({first.get('status')}): "
                                f"{first.get('detail', '')}")
                if first.get("status") == "import_error":
                    problems.append("a self-containment violation appears here as an import error")
            else:
                for row, v in zip(grid, first["predictions"]):
                    if v != v or v in (float("inf"), float("-inf")):
                        problems.append(f"predict{tuple(row)} returned {v}, not a finite float")
                second = evaluate(Path(tmp), "pass2", grid)
                if second.get("status") != "ok" or second["predictions"] != first["predictions"]:
                    problems.append("model.py is not deterministic")
                if not problems:
                    print("  model.py imports in isolation, is deterministic, returns finite values:")
                    for row, v in zip(grid, first["predictions"]):
                        print(f"    predict{tuple(row)} = {v:.4g}")
    print()
    if problems:
        print(f"{len(problems)} problem(s) found:")
        for p in problems:
            print(f"  - {p}")
        return 1
    print("model.py is present and well formed (format only).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
