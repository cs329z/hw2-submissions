"""Verifier: run the agent's hoiono on hidden scenarios and grade the outputs.

Reward = fraction of output groups passed (k / 5). Each group is one physical
quantity, checked on every link of all 8 hidden scenarios (112 links: high,
middle and low latitudes in both hemispheres, elevations 10-90 deg, varied
density parameters and degree-2 Gauss coefficients within 15% of IGRF 2025). Truth (cases.json) comes from make_cases.py:
adaptive quadrature of the exact Appleton-Hartree indices with B = -grad V by
numerical differentiation of the IGRF potential; cross-checked against a
third-order expansion (< 3 micrometres) and an analytic field (3e-9 relative).

  stec           slant TEC                              tol 0.005 TECU
  code_delays    group delay on L1 and L2               tol 0.15 mm
  phase_delays   phase delay on L1 and L2               tol 0.15 mm
  if_code        ionosphere-free code residual          tol 0.1 mm
  if_phase       ionosphere-free phase residual         tol 0.04 mm

First-order delays miss code/phase delays by millimetres; a second-order
expansion misses the ionosphere-free residuals by 0.09-1.7 mm (code) and
0.03-0.6 mm (phase); the wrong magneto-ionic mode misses them by 1.5-22 mm.
A correct third-order expansion is within 0.006 mm; the usual literature
third-order term (X^2 only, no Y^2 terms) is within 0.082 mm of the delays and
0.051/0.017 mm of the residuals, so it passes too, as does the exact index.
"""

from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP_DIR = Path(os.environ.get("HOIONO_APP_DIR", "/app"))
LOG_DIR = Path(os.environ.get("HOIONO_LOG_DIR", "/logs/verifier"))
TIMEOUT_S = 120

GROUPS = {
    "stec": (["stec_tecu"], 0.005),
    "code_delays": (["code_L1_m", "code_L2_m"], 1.5e-4),
    "phase_delays": (["phase_L1_m", "phase_L2_m"], 1.5e-4),
    "if_code": (["if_code_m"], 1e-4),
    "if_phase": (["if_phase_m"], 4e-5),
}
HEADER = ["link_id", "stec_tecu", "code_L1_m", "code_L2_m", "phase_L1_m", "phase_L2_m", "if_code_m", "if_phase_m"]


def run_case(work: Path, case: dict):
    links = work / "links.csv"
    with open(links, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(case["links"][0]))
        w.writeheader()
        for L in case["links"]:
            w.writerow({k: (f"{v:.4f}" if isinstance(v, float) else v) for k, v in L.items()})
    model = work / "model.json"
    model.write_text(json.dumps(case["model"]))
    out = work / "out.csv"
    t0 = time.time()
    proc = subprocess.run([sys.executable, "-m", "hoiono", "run", "--links", str(links),
                           "--model", str(model), "--out", str(out)],
                          cwd=APP_DIR, capture_output=True, text=True, timeout=TIMEOUT_S)
    if proc.returncode != 0:
        raise RuntimeError(f"hoiono exited {proc.returncode}: {proc.stderr.strip()[-600:]}")
    with open(out, newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != HEADER:
            raise RuntimeError(f"output header {reader.fieldnames} != {HEADER}")
        rows = {r["link_id"]: r for r in reader}
    return rows, time.time() - t0


def main() -> int:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    cases = json.loads((HERE / "cases.json").read_text())
    worst = {g: (0.0, "") for g in GROUPS}
    failed_runs = []
    with tempfile.TemporaryDirectory() as tmp:
        for case in cases:
            work = Path(tmp) / case["name"]
            work.mkdir()
            try:
                rows, secs = run_case(work, case)
            except Exception as exc:  # crash, timeout, bad output
                failed_runs.append(f"{case['name']}: {str(exc)[-600:]}")
                continue
            print(f"  {case['name']}: {len(rows)} rows in {secs:.1f} s")
            for g, (cols, tol) in GROUPS.items():
                for t in case["truth"]:
                    r = rows.get(t["link_id"])
                    for c in cols:
                        try:
                            err = abs(float(r[c]) - t[c]) if r is not None else float("inf")
                        except (TypeError, ValueError):
                            err = float("inf")
                        if not err == err:          # NaN
                            err = float("inf")
                        if err > worst[g][0]:
                            worst[g] = (err, f"{case['name']} {t['link_id']} {c}")
    report, passed = {}, 0
    for g, (cols, tol) in GROUPS.items():
        err, where = worst[g]
        ok = not failed_runs and err <= tol
        passed += ok
        report[g] = {"passed": ok, "max_abs_err": err, "tolerance": tol, "worst": where}
        print(f"[{'PASS' if ok else 'FAIL'}] {g:<13} max |err| {err:.3e} (tol {tol:.1e}) at {where}")
    for f in failed_runs:
        print(f"  RUN FAILED {f}")
    report["failed_runs"] = failed_runs
    reward = round(passed / len(GROUPS), 4)
    (LOG_DIR / "groups.json").write_text(json.dumps(report, indent=2))
    (LOG_DIR / "reward.txt").write_text(f"{reward}\n")
    print(f"groups passed: {passed}/{len(GROUPS)}  reward = {reward}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
