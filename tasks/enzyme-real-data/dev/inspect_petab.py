#!/usr/bin/env python3
"""Authoring helper: for a PEtab problem, compare the published model's predictions
(simulations.tsv) with the real measurements on the points we would withhold
(the last K points of every series). Reports chi2 per point using the PEtab noise.

    python dev/inspect_petab.py <repo>/problems/<Problem>/v1 [K]
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

root = Path(sys.argv[1])
K = int(sys.argv[2]) if len(sys.argv) > 2 else 2


def rd(name):
    return list(csv.DictReader(open(root / name), delimiter="\t"))


meas, sims, pars = rd("measurements.tsv"), rd("simulations.tsv"), rd("parameters.tsv")
nominal = {r["parameterId"]: float(r["nominalValue"]) for r in pars}


def sigma(row):
    v = row["noiseParameters"].strip()
    if not v:
        return None
    try:
        return float(v)
    except ValueError:
        return nominal[v] if v in nominal else None


assert len(meas) == len(sims)
simmap = defaultdict(list)
for s in sims:
    simmap[(s["observableId"], s["simulationConditionId"], float(s["time"]))].append(float(s["simulation"]))
series = defaultdict(list)
for m in meas:
    key = (m["observableId"], m["simulationConditionId"], float(m["time"]))
    series[(m["observableId"], m["simulationConditionId"])].append(
        (float(m["time"]), float(m["measurement"]), simmap[key][0], sigma(m)))

tot_all = n_all = tot_h = n_h = 0
for key, rows in sorted(series.items()):
    rows.sort()
    for j, (t, y, f, sg) in enumerate(rows):
        if sg is None:
            continue
        z = ((y - f) / sg) ** 2
        tot_all += z
        n_all += 1
        if j >= len(rows) - K:
            tot_h += z
            n_h += 1
print(f"{root.parent.name}: series {len(series)}, points {len(meas)}")
print(f"  published-model chi2/point  all data {tot_all / max(n_all, 1):.2f} (n={n_all})"
      f"   last-{K} per series {tot_h / max(n_h, 1):.2f} (n={n_h})")
