"""Verifier: fly /app/controller.py on the hidden scenarios.

Reward is 1 only if every flight lands safely, else 0. Each flight runs the
controller in a fresh process as the unprivileged user `nobody`, talking to
a clean copy of the simulator over a pipe. Per-flight results go to
/logs/verifier/flights.json.
"""

from __future__ import annotations

import json
import os
import select
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lander as L  # noqa: E402  (clean copy shipped with the tests)

LOG_DIR = Path("/logs/verifier")
MAX_MEAN_STEP_SEC = 0.002  # act() must answer in 2 ms on average (stated in the instruction)
START_TIMEOUT = 30.0  # seconds to import the controller and create it
CALL_TIMEOUT = 2.0  # a single act() call that takes longer than this fails the flight
TOTAL_BUDGET = 2400.0  # seconds for the whole evaluation
NOBODY = 65534


class ControllerProcess:
    def __init__(self, host_script: str, errlog):
        kwargs = {}
        if os.geteuid() == 0:
            kwargs = {"user": NOBODY, "group": NOBODY, "extra_groups": []}
        env = {
            "PATH": "/usr/local/bin:/usr/bin:/bin",
            "HOME": "/tmp",
            "PYTHONDONTWRITEBYTECODE": "1",
            "OMP_NUM_THREADS": "1",
            "OPENBLAS_NUM_THREADS": "1",
        }
        self.proc = subprocess.Popen(
            [sys.executable, "-u", host_script],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=errlog,
            cwd="/",
            env=env,
            text=True,
            bufsize=1,
            **kwargs,
        )

    def call(self, msg: dict, timeout: float) -> dict:
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()
        ready, _, _ = select.select([self.proc.stdout], [], [], timeout)
        if not ready:
            raise TimeoutError(f"no answer within {timeout:.1f} s")
        line = self.proc.stdout.readline()
        if not line:
            raise EOFError("controller process exited")
        return json.loads(line)

    def close(self) -> None:
        try:
            self.proc.kill()
            self.proc.wait(timeout=5)
        except Exception:
            pass


def fly(host_script: str, scenario: L.Scenario, errlog) -> tuple[L.FlightResult, float]:
    flight = L.Flight(scenario)
    proc = ControllerProcess(host_script, errlog)
    steps, busy = 0, 0.0
    try:
        reply = proc.call({"reset": True}, START_TIMEOUT)
        if "error" in reply:
            flight._finish("error", reply["error"])
        while not flight.done:
            obs = flight.observe()
            t0 = time.perf_counter()
            reply = proc.call({"obs": obs}, CALL_TIMEOUT)
            busy += time.perf_counter() - t0
            steps += 1
            if "error" in reply:
                flight._finish("error", reply["error"])
                break
            if busy > MAX_MEAN_STEP_SEC * steps + 1.0:
                flight._finish("error", "controller too slow (more than 2 ms per call on average)")
                break
            flight.step(reply["action"])
    except (TimeoutError, EOFError, OSError, ValueError) as exc:
        if not flight.done:
            flight._finish("error", f"controller process failed: {exc}")
    finally:
        proc.close()
    mean = busy / steps if steps else 0.0
    if flight.result.landed and mean > MAX_MEAN_STEP_SEC:
        flight._finish("error", f"controller too slow ({1000 * mean:.1f} ms per call on average)")
    return flight.result, mean


def main() -> int:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    scenarios = json.loads((HERE / "scenarios.json").read_text())

    # Hide the tests from the controller process, and give it a readable host script.
    os.chmod(HERE, 0o700)
    workdir = Path(tempfile.mkdtemp(prefix="lander-host-"))
    os.chmod(workdir, 0o755)
    host_script = str(workdir / "host.py")
    shutil.copy(HERE / "host.py", host_script)
    os.chmod(host_script, 0o644)

    errlog = open(LOG_DIR / "controller-stderr.txt", "w")
    deadline = time.monotonic() + TOTAL_BUDGET
    rows = []
    print(f"Flying {len(scenarios)} hidden scenarios with /app/controller.py")
    for item in scenarios:
        sc = L.Scenario.from_dict(item)
        if time.monotonic() > deadline:
            result, mean = L.FlightResult("error", "evaluation time budget used up", 0, 0, 0, 0, 0, 0, 0, 0), 0.0
        else:
            errlog.write(f"===== {item['id']}\n")
            errlog.flush()
            result, mean = fly(host_script, sc, errlog)
        row = {"id": item["id"], "outcome": result.outcome, "reason": result.reason, "time": round(result.time, 2),
               "x": round(result.x, 3), "vx": round(result.vx, 3), "vy": round(result.vy, 3),
               "tilt_deg": round(abs(result.theta) * 57.29578, 2), "fuel_left": round(result.fuel_left, 1),
               "mean_step_ms": round(1000 * mean, 3), "scenario": sc.to_dict()}
        rows.append(row)
        mark = "OK  " if result.landed else "FAIL"
        print(f"{mark} {item['id']:<12} {result.outcome:<8} t={result.time:6.1f}s fuel={result.fuel_left:6.1f}kg "
              f"x={result.x:7.2f} vx={result.vx:6.2f} vy={result.vy:6.2f} {result.reason}", flush=True)
    errlog.close()

    landed = sum(r["outcome"] == "landed" for r in rows)
    reward = 1 if landed == len(rows) else 0
    print(f"\nLanded {landed}/{len(rows)} flights. Reward: {reward}")
    (LOG_DIR / "flights.json").write_text(json.dumps({"landed": landed, "total": len(rows), "flights": rows}, indent=1))
    (LOG_DIR / "reward.txt").write_text(f"{reward}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
