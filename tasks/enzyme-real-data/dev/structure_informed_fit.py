#!/usr/bin/env python3
"""Identifiability check: fit the published model STRUCTURE to the TRAINING points
only (rate constants free, starting far from the published values) and score the
withheld points. Evidence that the data an agent receives are sufficient given the
right structure; it is not something an agent is handed.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

TASK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TASK / "solution"))
sys.path.insert(0, str(TASK / "dev"))
import reference_model as R  # noqa: E402
import published_models as P  # noqa: E402

H = json.loads((TASK / "tests/heldout.json").read_text())
C = R.CONSTANTS
SPECIES = P.BRUNO_SPECIES


def by_run(rows):
    g = defaultdict(list)
    for r in rows:
        g[r["run"]].append(r)
    return g


def predict_rows(system, theta, rows):
    out = {}
    if system == "system_1":
        rates = dict(zip(("k5", "kb1", "kb2", "kc1", "kc2", "kc4"), theta))
        for run, rs in by_run(rows).items():
            spec = C["system_1"]["runs"][run]
            times = sorted({r["time"] for r in rs})
            traj = P.bruno_simulate(spec["init"], spec["mult"], rates, times)
            for r in rs:
                sp = C["system_1"]["channels"][r["channel"]]
                out[id(r)] = traj[sp][times.index(r["time"])]
    else:
        nom = dict(zip(("k_phos", "k_imp_hetero", "k_imp_homo", "k_exp_hetero", "k_exp_homo",
                        "Epo_degradation_BaF3"), theta))
        times = sorted({r["time"] for r in rows})
        traj = P.boehm_simulate(nom, times)
        for r in rows:
            out[id(r)] = traj[C["system_2"]["channels"][r["channel"]]][times.index(r["time"])]
    return np.array([out[id(r)] for r in rows])


def fit(system, names, start):
    d = H[system]
    train, pts = d["train"], d["points"]
    y = np.array([r["value"] for r in train])

    def resid(logt):
        return (predict_rows(system, np.exp(logt), train) - y) / (0.1 * np.abs(y) + 0.3)

    sol = least_squares(resid, np.log(start), method="trf", max_nfev=150)
    theta = np.exp(sol.x)
    pred = predict_rows(system, theta, pts)
    z = np.mean([((p - r["value"]) / r["sigma"]) ** 2 for p, r in zip(pred, pts)])
    zp = np.mean([((r["published"] - r["value"]) / r["sigma"]) ** 2 for r in pts])
    print(f"{system}: structure fitted on training only -> held-out chi2/pt {z:.2f} "
          f"(published model {zp:.2f})")
    print("   fitted", {n: float(f"{v:.4g}") for n, v in zip(names, theta)})


fit("system_1", ("k5", "kb1", "kb2", "kc1", "kc2", "kc4"), [0.01, 0.05, 0.02, 0.01, 0.02, 0.02])
fit("system_2", ("k_phos", "k_imp_hetero", "k_imp_homo", "k_exp_hetero", "k_exp_homo", "deg"),
    [5000.0, 0.05, 20000.0, 1e-3, 0.02, 0.1])
