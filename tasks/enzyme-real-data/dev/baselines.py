#!/usr/bin/env python3
"""How do generic, mechanism-free analyses do on the withheld real points?

    python dev/baselines.py
Reports mean chi2 per withheld point (using the PEtab noise) for the published
model and several per-series curve-fitting baselines.
"""
import json
import warnings
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import curve_fit

warnings.filterwarnings("ignore")
TASK = Path(__file__).resolve().parent.parent
H = json.loads((TASK / "tests/heldout.json").read_text())


def series_of(train):
    s = defaultdict(list)
    for r in train:
        s[(r["run"], r["channel"])].append((r["time"], r["value"]))
    return {k: np.array(sorted(v)) for k, v in s.items()}


def sat_exp(t, a, b, k):
    return a + b * (1 - np.exp(-k * t))


def methods():
    def persistence(tr, t):
        return tr[-1, 1]

    def linear(tr, t):
        pts = tr[-3:]
        return np.polyval(np.polyfit(pts[:, 0], pts[:, 1], 1), t) if len(pts) > 1 else pts[-1, 1]

    def poly2(tr, t):
        return np.polyval(np.polyfit(tr[:, 0], tr[:, 1], min(2, len(tr) - 1)), t)

    def satexp(tr, t):
        try:
            p, _ = curve_fit(sat_exp, tr[:, 0], tr[:, 1], p0=[tr[0, 1], tr[-1, 1] - tr[0, 1], 0.02], maxfev=20000)
            return sat_exp(t, *p)
        except Exception:
            return tr[-1, 1]
    return {"persistence": persistence, "linear (last 3)": linear, "quadratic": poly2, "saturating exp": satexp}


for system, d in H.items():
    ser = series_of(d["train"])
    pts = d["points"]
    z_pub = np.mean([((p["published"] - p["value"]) / p["sigma"]) ** 2 for p in pts])
    print(f"\n{system} ({d['problem']}): {len(pts)} withheld points")
    print(f"  {'published model':<22} chi2/pt {z_pub:7.2f}")
    for name, f in methods().items():
        z = np.mean([((f(ser[(p['run'], p['channel'])], p["time"]) - p["value"]) / p["sigma"]) ** 2 for p in pts])
        print(f"  {name:<22} chi2/pt {z:7.2f}")
