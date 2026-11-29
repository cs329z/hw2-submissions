#!/usr/bin/env python3
"""Plain-Python ports of the two published models, checked against the
published simulations.tsv.

    python dev/published_models.py <path-to>/Benchmark-Models-PEtab/problems

Sources (both distributed in the PEtab Benchmark-Models collection, BSD-3):
  * Bruno et al., J Exp Bot 2016  - cleavage of carotenoids by CCD4
  * Boehm et al., J Proteome Res 2014 - STAT5 phosphorylation and shuttling
"""
import csv
import math
import sys
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp


def read_tsv(path):
    return list(csv.DictReader(open(path), delimiter="\t"))


def nominal(problem_dir):
    return {r["parameterId"]: float(r["nominalValue"])
            for r in read_tsv(Path(problem_dir) / "parameters.tsv")}


# ------------------------------------------------------------------- Bruno
BRUNO_SPECIES = ("bcar", "bcry", "b10", "bio", "ohb10", "ohbio", "zea")
BRUNO_OBS = {"ob10": "b10", "obcar": "bcar", "obcry": "bcry", "obio": "bio",
             "oohb10": "ohb10", "ozea": "zea"}


def bruno_condition(problem_dir, condition_id):
    """Initial state and rate multipliers for one condition (numbers resolved
    against the published nominal parameters)."""
    nom = nominal(problem_dir)
    row = next(r for r in read_tsv(Path(problem_dir) / "conditions.tsv")
               if r["conditionId"] == condition_id)

    def val(x):
        try:
            return float(x)
        except ValueError:
            return nom[x]

    init = {s: val(row[f"init_{s}"]) for s in ("b10", "bcar", "bcry", "ohb10", "zea")}
    mult = {k: val(row[f"{k}_multiplier"]) for k in
            ("k5", "kb1", "kb2", "kc1", "kc2", "kc4")}
    return init, mult, nom


def bruno_simulate(init, mult, nom, times):
    k = {n: nom[n] * mult[n] for n in ("k5", "kb1", "kb2", "kc1", "kc2", "kc4")}
    y0 = [init.get(s, 0.0) for s in BRUNO_SPECIES]

    def rhs(_t, y):
        bcar, bcry, b10, bio, ohb10, ohbio, zea = y
        v1, v2 = k["kb1"] * bcar, k["kb2"] * b10
        v3, v4 = k["kc1"] * bcry, k["kc2"] * bcry
        v5, v6 = k["kc4"] * ohb10, k["k5"] * zea
        return [-v1, -v3 - v4, v1 - v2 + v3, v1 + v2 + v4, v4 - v5 + v6, v3 + v5 + v6, -v6]

    times = np.asarray(times, float)
    order = np.argsort(times)
    sol = solve_ivp(rhs, (0.0, float(times.max())), y0, t_eval=times[order],
                    method="LSODA", rtol=1e-10, atol=1e-12)
    out = np.empty((len(BRUNO_SPECIES), len(times)))
    out[:, order] = sol.y
    return {s: out[i] for i, s in enumerate(BRUNO_SPECIES)}


# ------------------------------------------------------------------- Boehm
def boehm_simulate(nom, times, return_states=False):
    cyt, nuc = 1.4, 0.45
    kp, kih, kio = nom["k_phos"], nom["k_imp_hetero"], nom["k_imp_homo"]
    keh, keo = nom["k_exp_hetero"], nom["k_exp_homo"]
    deg = nom["Epo_degradation_BaF3"]
    spec = 0.107
    ratio = 0.693
    a0, b0 = 207.6 * ratio, 207.6 * (1.0 - ratio)   # SBML initial assignments (concentrations)

    def rhs(t, y):
        sA, sB, pAB, pAA, pBB, nAA, nAB, nBB = y
        epo = 1.25e-7 * math.exp(-deg * t)
        v1 = cyt * epo * sA * sA * kp
        v2 = cyt * epo * sA * sB * kp
        v3 = cyt * epo * sB * sB * kp
        v4, v5, v6 = cyt * kio * pAA, cyt * kih * pAB, cyt * kio * pBB
        v7, v8, v9 = nuc * keo * nAA, nuc * keh * nAB, nuc * keo * nBB
        return [(-2 * v1 - v2 + 2 * v7 + v8) / cyt, (-v2 - 2 * v3 + v8 + 2 * v9) / cyt,
                (v2 - v5) / cyt, (v1 - v4) / cyt, (v3 - v6) / cyt,
                (v4 - v7) / nuc, (v5 - v8) / nuc, (v6 - v9) / nuc]

    times = np.asarray(times, float)
    order = np.argsort(times)
    sol = solve_ivp(rhs, (0.0, float(times.max())), [a0, b0, 0, 0, 0, 0, 0, 0],
                    t_eval=times[order], method="Radau", rtol=1e-10, atol=1e-12)
    y = np.empty((8, len(times)))
    y[:, order] = sol.y
    if return_states:
        return y
    sA, sB, pAB, pAA, pBB = y[0], y[1], y[2], y[3], y[4]
    c = spec
    pA = (100 * pAB + 200 * pAA * c) / (pAB + sA * c + 2 * pAA * c)
    pB = -(100 * pAB - 200 * pBB * (c - 1)) / ((sB * (c - 1) - pAB) + 2 * pBB * (c - 1))
    rA = (100 * pAB + 100 * sA * c + 200 * pAA * c) / (
        2 * pAB + sA * c + 2 * pAA * c - sB * (c - 1) - 2 * pBB * (c - 1))
    return {"pSTAT5A_rel": pA, "pSTAT5B_rel": pB, "rSTAT5A_rel": rA}


# --------------------------------------------------------------------- check
def check(problems_root):
    root = Path(problems_root)
    # Bruno
    d = root / "Bruno_JExpBot2016" / "v1"
    sims = read_tsv(d / "simulations.tsv")
    worst = 0.0
    for cond in sorted({r["simulationConditionId"] for r in sims}):
        init, mult, nom = bruno_condition(d, cond)
        rows = [r for r in sims if r["simulationConditionId"] == cond]
        times = sorted({float(r["time"]) for r in rows})
        traj = bruno_simulate(init, mult, nom, times)
        for r in rows:
            mine = traj[BRUNO_OBS[r["observableId"]]][times.index(float(r["time"]))]
            worst = max(worst, abs(mine - float(r["simulation"])) / max(abs(float(r["simulation"])), 1e-3))
    print(f"Bruno : max relative deviation from published simulation = {worst:.2e}")
    # Boehm
    d = root / "Boehm_JProteomeRes2014" / "v1"
    sims = read_tsv(d / "simulations.tsv")
    nom = nominal(d)
    times = sorted({float(r["time"]) for r in sims})
    traj = boehm_simulate(nom, times)
    worst = 0.0
    for r in sims:
        mine = traj[r["observableId"]][times.index(float(r["time"]))]
        worst = max(worst, abs(mine - float(r["simulation"])) / max(abs(float(r["simulation"])), 1.0))
    print(f"Boehm : max relative deviation from published simulation = {worst:.2e}")


if __name__ == "__main__":
    check(sys.argv[1])
