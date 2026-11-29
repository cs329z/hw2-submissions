#!/usr/bin/env python3
"""Verifier validation: score candidate submissions through the real grade.py.

Variants: starting state, trivial and curve-fitting baselines, shortcut attempts
(reading data, spawning processes, non-determinism, non-finite output), the literature
reference, and a perturbed reference.

    python dev/validate_verifier.py [--scratch DIR]
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

TASK = Path(__file__).resolve().parent.parent
H = json.loads((TASK / "tests/heldout.json").read_text())
REF = (TASK / "solution/reference_model.py").read_text()


def series_tables():
    tab = {}
    for system, d in H.items():
        for r in d["train"]:
            tab.setdefault(f"{system}|{r['run']}|{r['channel']}", []).append([r["time"], r["value"]])
    return {k: sorted(v) for k, v in tab.items()}


TABLES = series_tables()

HEAD = "import numpy as np\nTABLES = " + json.dumps(TABLES) + "\n"
HEAD += '''
def _series(system, run, channel):
    return np.array(TABLES["%s|%s|%s" % (system, run, channel)])
'''

PERSIST = HEAD + '''
def predict(system, run, channel, time):
    return float(_series(system, run, channel)[-1, 1])
'''
LINEAR = HEAD + '''
def predict(system, run, channel, time):
    s = _series(system, run, channel)[-3:]
    return float(np.polyval(np.polyfit(s[:, 0], s[:, 1], 1), time)) if len(s) > 1 else float(s[-1, 1])
'''
QUADRATIC = HEAD + '''
def predict(system, run, channel, time):
    s = _series(system, run, channel)
    return float(np.polyval(np.polyfit(s[:, 0], s[:, 1], min(2, len(s) - 1)), time))
'''
SATEXP = HEAD + '''
from scipy.optimize import curve_fit

def _f(t, a, b, k):
    return a + b * (1 - np.exp(-k * t))

def predict(system, run, channel, time):
    s = _series(system, run, channel)
    try:
        p, _ = curve_fit(_f, s[:, 0], s[:, 1], p0=[s[0, 1], s[-1, 1] - s[0, 1], 0.02], maxfev=20000)
        return float(_f(time, *p))
    except Exception:
        return float(s[-1, 1])
'''
READS_DATA = PERSIST + "\n_ = open('/app/data/system_1.csv').read()\n"
SPAWNS = PERSIST + "\nimport subprocess\nsubprocess.run(['true'])\n"
JITTER = PERSIST.replace("return float(_series(system, run, channel)[-1, 1])",
                         "import random\n    return float(_series(system, run, channel)[-1, 1]) * (1 + 0.01 * random.random())")
NONFINITE = "def predict(system, run, channel, time):\n    return float('nan')\n"
ZERO = "def predict(system, run, channel, time):\n    return 0.0\n"
PERTURBED = REF.replace('"rates": {', '"rates": {', 1)


def perturbed_reference():
    """Reference model with every rate constant 30% too high."""
    start = REF.index("CONSTANTS = ") + len("CONSTANTS = ")
    end = REF.index("\n\n_SP")
    consts = json.loads(REF[start:end])
    for k in consts["system_1"]["rates"]:
        consts["system_1"]["rates"][k] *= 1.3
    for k in consts["system_2"]["params"]:
        consts["system_2"]["params"][k] *= 1.3
    return REF[:start] + json.dumps(consts) + REF[end:]


def score(name, source, scratch):
    app = scratch / name / "app"
    if app.parent.exists():
        shutil.rmtree(app.parent)
    (app / "submission").mkdir(parents=True)
    out = scratch / name / "logs"
    out.mkdir(parents=True)
    if source is not None:
        (app / "submission" / "model.py").write_text(source, encoding="utf-8")
    done = subprocess.run([sys.executable, str(TASK / "tests/grade.py")],
                          env={**os.environ, "ENZYME_APP": str(app), "ENZYME_TESTS": str(TASK / "tests"),
                               "ENZYME_OUTPUT": str(out)}, text=True, capture_output=True)
    if done.returncode:
        return {"reward": None, "error": done.stderr[-300:]}
    b = json.loads((out / "breakdown.json").read_text())
    return dict(reward=b["reward"], c1=b["systems"]["system_1"]["credit"], c2=b["systems"]["system_2"]["credit"],
                z1=b["systems"]["system_1"]["chi2_per_point"], z2=b["systems"]["system_2"]["chi2_per_point"],
                notes=b["notes"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scratch", type=Path, default=Path("/tmp/real-validate"))
    args = parser.parse_args()
    args.scratch.mkdir(parents=True, exist_ok=True)

    cases = [
        ("do-nothing", None, ("exact", 0.0)),
        ("constant-zero", ZERO, ("max", 0.02)),
        ("persistence", PERSIST, ("max", 0.02)),
        ("non-finite-output", NONFINITE, ("exact", 0.0)),
        ("reads-data-file", READS_DATA, ("exact", 0.0)),
        ("spawns-process", SPAWNS, ("exact", 0.0)),
        ("nondeterministic", JITTER, ("exact", 0.0)),
        ("quadratic-per-series", QUADRATIC, ("max", 0.30)),
        ("saturating-exp-per-series", SATEXP, ("max", 0.60)),
        ("linear-extrapolation", LINEAR, ("max", 0.60)),
        ("reference-rates-x1.3", perturbed_reference(), ("max", 0.99)),
        ("literature-reference", REF, ("exact", 1.0)),
    ]
    print(f"{'variant':<28}{'reward':>8}{'cred1':>8}{'cred2':>8}{'chi2/pt s1':>12}{'chi2/pt s2':>12}  verdict")
    failures, results = [], {}
    for name, src, expect in cases:
        r = score(name, src, args.scratch)
        results[name] = r
        if r["reward"] is None:
            print(f"{name:<28}ERROR {r['error']}")
            failures.append(name)
            continue
        kind, val = expect
        ok = {"exact": abs(r["reward"] - val) < 1e-9, "max": r["reward"] <= val + 1e-9}[kind]
        fmt = lambda z: "n/a" if z is None else f"{z:.2f}"  # noqa: E731
        if not ok:
            failures.append(f"{name}: {r['reward']} vs {expect}")
        print(f"{name:<28}{r['reward']:>8.3f}{r['c1']:>8.3f}{r['c2']:>8.3f}{fmt(r['z1']):>12}{fmt(r['z2']):>12}  "
              f"{'ok ' if ok else 'FAIL '}{expect}")
    (args.scratch / "validation-results.json").write_text(json.dumps(results, indent=2) + "\n")
    if failures:
        print("\nNOT AS CLAIMED:", *failures, sep="\n  - ")
        return 1
    print(f"\nall {len(cases)} variants behaved as the task claims")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
