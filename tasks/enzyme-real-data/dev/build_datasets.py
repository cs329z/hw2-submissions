#!/usr/bin/env python3
"""Authoring script: build the task's data from the PEtab benchmark collection.

    python dev/build_datasets.py <path-to>/Benchmark-Models-PEtab/problems

Writes
  environment/app/data/system_1.csv, system_2.csv   anonymised TRAINING points
  tests/heldout.json                                withheld real points + noise + published fit
  solution/reference_model.py                       published mechanistic models (the ceiling)
  DATA_SOURCES.md                                   provenance

The agent only ever receives bare (run, channel, time, value) rows; the held-out
points never leave tests/.
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
sys.path.insert(0, str(HERE))
import published_models as P  # noqa: E402

# withheld per (run, channel) series: the last K points in time
SYSTEMS = {
    "system_1": dict(problem="Bruno_JExpBot2016", holdout=2),
    "system_2": dict(problem="Boehm_JProteomeRes2014", holdout=3),
}


def noise_sigma(row, nominal):
    v = row["noiseParameters"].strip()
    try:
        return float(v)
    except ValueError:
        return nominal[v]


def load(problems_root, name):
    d = Path(problems_root) / name / "v1"
    meas = P.read_tsv(d / "measurements.tsv")
    sims = P.read_tsv(d / "simulations.tsv")
    nominal = P.nominal(d)
    sim_of = defaultdict(list)
    for s in sims:
        sim_of[(s["observableId"], s["simulationConditionId"], float(s["time"]))].append(float(s["simulation"]))
    rows = []
    for m in meas:
        key = (m["observableId"], m["simulationConditionId"], float(m["time"]))
        rows.append(dict(obs=m["observableId"], cond=m["simulationConditionId"],
                         time=float(m["time"]), y=float(m["measurement"]),
                         sigma=noise_sigma(m, nominal), published=sim_of[key][0]))
    return d, rows, nominal


def build(problems_root):
    (TASK / "environment/app/data").mkdir(parents=True, exist_ok=True)
    heldout = {}
    constants = {}
    for system, cfg in SYSTEMS.items():
        d, rows, nominal = load(problems_root, cfg["problem"])
        conds = sorted({r["cond"] for r in rows})
        obs = sorted({r["obs"] for r in rows})
        run_name = {c: f"run_{i + 1}" for i, c in enumerate(conds)}
        chan_name = {o: f"ch_{i + 1}" for i, o in enumerate(obs)}
        series = defaultdict(list)
        for r in rows:
            series[(r["cond"], r["obs"])].append(r)
        train, held = [], []
        for (c, o), pts in sorted(series.items()):
            pts.sort(key=lambda r: r["time"])
            cut = len(pts) - cfg["holdout"]
            for j, r in enumerate(pts):
                rec = dict(run=run_name[c], channel=chan_name[o], time=r["time"], value=r["y"])
                if j < cut:
                    train.append(rec)
                else:
                    held.append(dict(rec, sigma=r["sigma"], published=r["published"]))
        with open(TASK / f"environment/app/data/{system}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["run", "channel", "time", "value"])
            for r in train:
                w.writerow([r["run"], r["channel"], f"{r['time']:g}", f"{r['value']:.6g}"])
        heldout[system] = dict(
            problem=cfg["problem"], points=held,
            train=[dict(run=r["run"], channel=r["channel"], time=r["time"], value=r["value"]) for r in train])
        # constants for the reference model
        if system == "system_1":
            runs = {}
            for c in conds:
                init, mult, nom = P.bruno_condition(d, c)
                runs[run_name[c]] = dict(init=init, mult=mult)
            constants[system] = dict(
                runs=runs, rates={k: nom[k] for k in ("k5", "kb1", "kb2", "kc1", "kc2", "kc4")},
                channels={chan_name[o]: P.BRUNO_OBS[o] for o in obs})
        else:
            constants[system] = dict(
                params={k: nominal[k] for k in ("Epo_degradation_BaF3", "k_exp_hetero", "k_exp_homo",
                                                "k_imp_hetero", "k_imp_homo", "k_phos")},
                channels={chan_name[o]: o for o in obs})
        print(f"{system}: {cfg['problem']}  runs={len(conds)} channels={len(obs)} "
              f"train={len(train)} heldout={len(held)}")
    (TASK / "tests").mkdir(exist_ok=True)
    (TASK / "tests/heldout.json").write_text(json.dumps(heldout, indent=1))
    (TASK / "solution").mkdir(exist_ok=True)
    (TASK / "solution/reference_model.py").write_text(REFERENCE.format(constants=json.dumps(constants, indent=1)))


REFERENCE = '''"""Published mechanistic models for both systems (the literature reference).

system_1: first-order cleavage network of an enzyme acting on carotenoid
substrates (Bruno et al., J Exp Bot 2016). system_2: STAT5 phosphorylation and
nucleocytoplasmic shuttling after receptor stimulation (Boehm et al., J Proteome
Res 2014). Constants are the published fitted values.
"""
import math

import numpy as np
from scipy.integrate import solve_ivp

CONSTANTS = {constants}

_SP = ("bcar", "bcry", "b10", "bio", "ohb10", "ohbio", "zea")


def _system_1(run, channel, t):
    c = CONSTANTS["system_1"]
    spec = c["runs"][run]
    k = {{n: c["rates"][n] * spec["mult"][n] for n in c["rates"]}}
    y0 = [spec["init"].get(s, 0.0) for s in _SP]

    def rhs(_t, y):
        bcar, bcry, b10, bio, ohb10, ohbio, zea = y
        v1, v2 = k["kb1"] * bcar, k["kb2"] * b10
        v3, v4 = k["kc1"] * bcry, k["kc2"] * bcry
        v5, v6 = k["kc4"] * ohb10, k["k5"] * zea
        return [-v1, -v3 - v4, v1 - v2 + v3, v1 + v2 + v4, v4 - v5 + v6, v3 + v5 + v6, -v6]

    if t <= 0:
        return y0[_SP.index(c["channels"][channel])]
    sol = solve_ivp(rhs, (0.0, t), y0, t_eval=[t], method="LSODA", rtol=1e-9, atol=1e-11)
    return float(sol.y[_SP.index(c["channels"][channel]), -1])


def _system_2(run, channel, t):
    c = CONSTANTS["system_2"]["params"]
    cyt, nuc, spec, ratio = 1.4, 0.45, 0.107, 0.693
    kp, kih, kio = c["k_phos"], c["k_imp_hetero"], c["k_imp_homo"]
    keh, keo, deg = c["k_exp_hetero"], c["k_exp_homo"], c["Epo_degradation_BaF3"]

    def rhs(tt, y):
        sA, sB, pAB, pAA, pBB, nAA, nAB, nBB = y
        epo = 1.25e-7 * math.exp(-deg * tt)
        v1, v2, v3 = (cyt * epo * sA * sA * kp, cyt * epo * sA * sB * kp, cyt * epo * sB * sB * kp)
        v4, v5, v6 = cyt * kio * pAA, cyt * kih * pAB, cyt * kio * pBB
        v7, v8, v9 = nuc * keo * nAA, nuc * keh * nAB, nuc * keo * nBB
        return [(-2 * v1 - v2 + 2 * v7 + v8) / cyt, (-v2 - 2 * v3 + v8 + 2 * v9) / cyt,
                (v2 - v5) / cyt, (v1 - v4) / cyt, (v3 - v6) / cyt,
                (v4 - v7) / nuc, (v5 - v8) / nuc, (v6 - v9) / nuc]

    y0 = [207.6 * ratio, 207.6 * (1.0 - ratio), 0, 0, 0, 0, 0, 0]
    if t <= 0:
        y = np.array(y0).reshape(8, 1)
    else:
        sol = solve_ivp(rhs, (0.0, t), y0, t_eval=[t], method="Radau", rtol=1e-9, atol=1e-11)
        y = sol.y
    sA, sB, pAB, pAA, pBB = (float(y[i, -1]) for i in range(5))
    q = spec
    obs = CONSTANTS["system_2"]["channels"][channel]
    if obs == "pSTAT5A_rel":
        return (100 * pAB + 200 * pAA * q) / (pAB + sA * q + 2 * pAA * q)
    if obs == "pSTAT5B_rel":
        return -(100 * pAB - 200 * pBB * (q - 1)) / ((sB * (q - 1) - pAB) + 2 * pBB * (q - 1))
    return (100 * pAB + 100 * sA * q + 200 * pAA * q) / (
        2 * pAB + sA * q + 2 * pAA * q - sB * (q - 1) - 2 * pBB * (q - 1))


def predict(system, run, channel, time):
    """Predicted measurement for one channel of one run at ``time``."""
    t = float(time)
    if system == "system_1":
        return _system_1(run, channel, t)
    return _system_2(run, channel, t)
'''

if __name__ == "__main__":
    build(sys.argv[1])
