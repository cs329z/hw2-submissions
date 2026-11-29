#!/usr/bin/env python3
"""Verifier for enzyme-real-data.

For each of two systems, model.predict is called on the withheld REAL measurements
(the last points of every run/channel series). Error is the mean of
((prediction - measurement) / sigma)^2 over those points, with sigma the measurement
noise estimated by the original authors. That is compared on a log scale with two anchors:

    z_full  = max(2 * z_ref, 1 + 3*sqrt(2/n))
                                    z_ref = same statistic for the literature's fitted
                                    mechanistic model on the same points; the second term is
                                    the 3-sigma noise-only bound for n points   -> credit 1
    z_zero  = persistence baseline  (carry each series' last observed value forward)
                                                                              -> credit 0
    credit  = clip( ln(z_zero / z) / ln(z_zero / z_full), 0, 1 )

reward = mean credit over the two systems. Writes /logs/verifier/reward.txt and
/logs/verifier/breakdown.json.
"""
from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = Path(os.environ.get("ENZYME_APP", "/app"))
TESTS = Path(os.environ.get("ENZYME_TESTS", str(HERE)))
OUT = Path(os.environ.get("ENZYME_OUTPUT", "/logs/verifier"))
SUB = APP / "submission"
SYSTEMS = ("system_1", "system_2")
FULL_FACTOR = 2.0


def noise_floor(n):
    """3-sigma upper bound of mean chi2 per point from noise alone (chi2 has variance 2/n)."""
    return 1.0 + 3.0 * math.sqrt(2.0 / n)


def run_model(grid, scratch, tag):
    src = SUB / "model.py"
    if not src.is_file():
        return {"status": "missing", "detail": "/app/submission/model.py does not exist"}
    work = scratch / tag
    work.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, work / "model.py")
    shutil.copy2(TESTS / "model_runner.py", work / "model_runner.py")
    (work / "grid.json").write_text(json.dumps(grid))
    try:
        done = subprocess.run([sys.executable, "-I", "model_runner.py", "grid.json", "out.json"],
                              cwd=work, text=True, capture_output=True, timeout=240,
                              env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(work)})
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "detail": "model.py did not finish within 240s"}
    if not (work / "out.json").is_file():
        return {"status": "crashed", "detail": (done.stderr or "").strip()[-500:]}
    result = json.loads((work / "out.json").read_text())
    result["stderr_tail"] = (done.stderr or "").strip()[-400:]
    return result


def persistence(train, run, channel):
    pts = [r for r in train if r["run"] == run and r["channel"] == channel]
    return max(pts, key=lambda r: r["time"])["value"]


def finite(x):
    return x is not None and x == x and x not in (float("inf"), float("-inf"))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    held = json.loads((TESTS / "heldout.json").read_text())
    grid, index = [], []
    for system in SYSTEMS:
        for k, p in enumerate(held[system]["points"]):
            grid.append([system, p["run"], p["channel"], p["time"]])
            index.append((system, k))
    notes = []
    with tempfile.TemporaryDirectory(prefix="real-grade-") as tmp:
        scratch = Path(tmp)
        first = run_model(grid, scratch, "pass1")
        second = run_model(grid, scratch, "pass2") if first.get("status") == "ok" else {}
    if first.get("status") == "ok":
        preds = first["predictions"]
        if second.get("status") != "ok" or second["predictions"] != preds:
            notes.append("model.py is not deterministic; prediction credit withheld")
            preds = [None] * len(grid)
    else:
        notes.append(f"model.py could not be evaluated ({first.get('status')}): {first.get('detail', '')}")
        if first.get("stderr_tail"):
            notes.append(f"stderr: {first['stderr_tail']}")
        preds = [None] * len(grid)

    by_system = defaultdict(list)
    for (system, k), pred in zip(index, preds):
        by_system[system].append((held[system]["points"][k], pred))

    result, credits = {}, []
    for system in SYSTEMS:
        pts = by_system[system]
        train = held[system]["train"]
        z_ref = sum(((p["published"] - p["value"]) / p["sigma"]) ** 2 for p, _ in pts) / len(pts)
        z_zero = sum(((persistence(train, p["run"], p["channel"]) - p["value"]) / p["sigma"]) ** 2
                     for p, _ in pts) / len(pts)
        z_full = max(FULL_FACTOR * z_ref, noise_floor(len(pts)))
        if all(finite(pr) for _, pr in pts):
            z = sum(((pr - p["value"]) / p["sigma"]) ** 2 for p, pr in pts) / len(pts)
            if z_zero <= z_full:
                credit = 1.0 if z <= z_full else 0.0
            else:
                credit = max(0.0, min(1.0, math.log(z_zero / max(z, 1e-12)) / math.log(z_zero / z_full)))
        else:
            z, credit = None, 0.0
            if first.get("status") == "ok" and second.get("status") == "ok":
                notes.append(f"{system}: model returned a non-finite value on a held-out point")
        credits.append(credit)
        result[system] = dict(chi2_per_point=z, chi2_reference=z_ref, chi2_full_credit=z_full,
                              chi2_persistence=z_zero, credit=round(credit, 6), n_points=len(pts),
                              points=[dict(run=p["run"], channel=p["channel"], time=p["time"],
                                           measured=p["value"], predicted=pr,
                                           z=None if not finite(pr) else ((pr - p["value"]) / p["sigma"]) ** 2)
                                      for p, pr in pts])
    reward = round(sum(credits) / len(credits), 6)
    breakdown = dict(reward=reward, systems=result, notes=notes)
    (OUT / "breakdown.json").write_text(json.dumps(breakdown, indent=2) + "\n", encoding="utf-8")
    (OUT / "reward.txt").write_text(f"{reward}\n", encoding="utf-8")
    for s in SYSTEMS:
        r = result[s]
        zz = "n/a" if r["chi2_per_point"] is None else f"{r['chi2_per_point']:.2f}"
        print(f"{s}: chi2/pt {zz}  (reference {r['chi2_reference']:.2f}, full credit <= "
              f"{r['chi2_full_credit']:.2f}, persistence {r['chi2_persistence']:.1f})  credit {r['credit']:.3f}")
    for n in notes:
        print(f"note: {n}")
    print(f"reward {reward}")


if __name__ == "__main__":
    main()
