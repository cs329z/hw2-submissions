"""Published mechanistic models for both systems (the literature reference).

system_1: first-order cleavage network of an enzyme acting on carotenoid
substrates (Bruno et al., J Exp Bot 2016). system_2: STAT5 phosphorylation and
nucleocytoplasmic shuttling after receptor stimulation (Boehm et al., J Proteome
Res 2014). Constants are the published fitted values.
"""
import math

import numpy as np
from scipy.integrate import solve_ivp

CONSTANTS = {
 "system_1": {
  "runs": {
   "run_1": {
    "init": {
     "b10": 4.22228991356159,
     "bcar": 0.0,
     "bcry": 0.0,
     "ohb10": 0.0,
     "zea": 0.0
    },
    "mult": {
     "k5": 0.0,
     "kb1": 0.0,
     "kb2": 1.0,
     "kc1": 1.0,
     "kc2": 0.0,
     "kc4": 1.0
    }
   },
   "run_2": {
    "init": {
     "b10": 0.0,
     "bcar": 4.44029572277168,
     "bcry": 0.0,
     "ohb10": 0.0,
     "zea": 0.0
    },
    "mult": {
     "k5": 1.0,
     "kb1": 1.0,
     "kb2": 1.0,
     "kc1": 0.0,
     "kc2": 0.0,
     "kc4": 0.0
    }
   },
   "run_3": {
    "init": {
     "b10": 0.0,
     "bcar": 3.30171980495163,
     "bcry": 0.0,
     "ohb10": 0.0,
     "zea": 0.0
    },
    "mult": {
     "k5": 0.516831766210391,
     "kb1": 0.516831766210391,
     "kb2": 0.516831766210391,
     "kc1": 0.516831766210391,
     "kc2": 0.516831766210391,
     "kc4": 0.516831766210391
    }
   },
   "run_4": {
    "init": {
     "b10": 0.0,
     "bcar": 0.0,
     "bcry": 5.21693865661801,
     "ohb10": 0.0,
     "zea": 0.0
    },
    "mult": {
     "k5": 1.0,
     "kb1": 0.0,
     "kb2": 1.0,
     "kc1": 1.0,
     "kc2": 1.0,
     "kc4": 1.0
    }
   },
   "run_5": {
    "init": {
     "b10": 0.0,
     "bcar": 0.0,
     "bcry": 0.0,
     "ohb10": 1.73724675926262,
     "zea": 0.0
    },
    "mult": {
     "k5": 0.0,
     "kb1": 0.0,
     "kb2": 1.0,
     "kc1": 0.0,
     "kc2": 0.0,
     "kc4": 1.0
    }
   },
   "run_6": {
    "init": {
     "b10": 0.0,
     "bcar": 0.0,
     "bcry": 0.0,
     "ohb10": 0.0,
     "zea": 2.95812301577671
    },
    "mult": {
     "k5": 0.516831766210391,
     "kb1": 0.0,
     "kb2": 0.0,
     "kc1": 0.0,
     "kc2": 0.0,
     "kc4": 0.516831766210391
    }
   }
  },
  "rates": {
   "k5": 0.003086673219173,
   "kb1": 0.016628409992721,
   "kb2": 0.005843831819271,
   "kc1": 0.001678825242274,
   "kc2": 0.006975989070463,
   "kc4": 0.006082700899195
  },
  "channels": {
   "ch_1": "b10",
   "ch_2": "bcar",
   "ch_3": "bcry",
   "ch_4": "ohb10",
   "ch_5": "zea"
  }
 },
 "system_2": {
  "params": {
   "Epo_degradation_BaF3": 0.026982514033029,
   "k_exp_hetero": 1.00067973851508e-05,
   "k_exp_homo": 0.006170228086381,
   "k_imp_hetero": 0.0163679184468,
   "k_imp_homo": 97749.3794024716,
   "k_phos": 15766.5070195731
  },
  "channels": {
   "ch_1": "pSTAT5A_rel",
   "ch_2": "pSTAT5B_rel",
   "ch_3": "rSTAT5A_rel"
  }
 }
}

_SP = ("bcar", "bcry", "b10", "bio", "ohb10", "ohbio", "zea")


def _system_1(run, channel, t):
    c = CONSTANTS["system_1"]
    spec = c["runs"][run]
    k = {n: c["rates"][n] * spec["mult"][n] for n in c["rates"]}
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
