"""Verifier for flash-kv. Reward 1 only if every crash check on every workload passes.

For each hidden workload (tests/workloads.py):
  1. record: run the workload against /app/kv.py on a recording BlockDevice (fresh process).
  2. check:  in a *different* fresh process, rebuild the device at sampled crash points,
             generate post-crash images under the documented power-loss model, recover, and
             check durability/atomicity; also crash during recovery and after continuing.
Both phases run as user `nobody` (when the verifier is root), with an audit hook that
blocks file writes, sockets and subprocesses, using the verifier's own flash.py.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

TESTS = Path(__file__).resolve().parent
APP = Path(os.environ.get("VERIFY_APP", "/app"))
LOGS = Path(os.environ.get("VERIFY_LOGS", "/logs/verifier"))
TIMEOUT = {"record": 180, "check": 600}
BUDGET = 1050          # seconds for all workloads together (task.toml verifier timeout is 1200)
DEADLINE = time.time() + BUDGET

sys.path.insert(0, str(TESTS))
from workloads import WORKLOADS  # noqa: E402


def run_phase(workdir: Path, mode: str, wid: str, stdin: str | None = None) -> dict:
    env = {"PATH": "/usr/bin:/bin", "KV_APP_DIR": str(APP), "PYTHONDONTWRITEBYTECODE": "1", "HOME": str(workdir)}
    as_root = os.geteuid() == 0
    proc = subprocess.run([sys.executable, "-I", str(workdir / "harness.py"), mode, wid], input=stdin,
                          capture_output=True, text=True, cwd=workdir, env=env,
                          timeout=max(1.0, min(TIMEOUT[mode], DEADLINE - time.time())),
                          user="nobody" if as_root else None)
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"fatal": f"{mode} produced no result (exit {proc.returncode}): {proc.stderr[-1500:]}"}


def main() -> int:
    LOGS.mkdir(parents=True, exist_ok=True)
    reward, report = 0, {"workloads": {}}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            for f in ("harness.py", "flash.py", "workloads.py"):
                shutil.copy(TESTS / f, work / f)
            os.chmod(tmp, 0o755)
            for f in work.iterdir():
                os.chmod(f, 0o644)
            all_ok = True
            for wid in WORKLOADS:
                t0 = time.time()
                entry = {}
                try:
                    rec = run_phase(work, "record", wid)
                    if "fatal" in rec:
                        entry = {"ok": False, "error": "workload run failed: " + rec["fatal"]}
                    else:
                        entry["device_ops"] = len(rec["log"])
                        res = run_phase(work, "check", wid, json.dumps(rec))
                        if "fatal" in res:
                            entry.update(ok=False, error="crash checks failed to run: " + res["fatal"])
                        else:
                            problems = res["n_violations"] + len(rec["errors"])
                            entry.update(ok=problems == 0, crash_points=res["crash_points"],
                                         recoveries=res["recoveries"], violations=res["n_violations"],
                                         examples=rec["errors"][:5] + res["violations"])
                except subprocess.TimeoutExpired as exc:
                    entry = {"ok": False, "error": f"timed out ({exc.timeout}s)"}
                entry["seconds"] = round(time.time() - t0, 1)
                report["workloads"][wid] = entry
                all_ok &= entry["ok"]
                status = "PASS" if entry["ok"] else "FAIL"
                print(f"[{status}] {wid}: " + ", ".join(f"{k}={v}" for k, v in entry.items()
                                                        if k not in ("ok", "examples", "error")))
                for line in ([entry["error"]] if "error" in entry else entry.get("examples", []))[:4]:
                    print(f"        {line[:300]}")
            reward = int(all_ok)
    except Exception:  # never leave the reward unwritten
        traceback.print_exc()
        report["error"] = traceback.format_exc()[-2000:]
    report["reward"] = reward
    (LOGS / "details.json").write_text(json.dumps(report, indent=2))
    (LOGS / "reward.txt").write_text(f"{reward}\n")
    print(f"reward {reward}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
