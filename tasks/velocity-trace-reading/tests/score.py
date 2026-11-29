"""Verifier. Each chart passes or fails; the reward is 1 only if every chart passes, otherwise 0.

A chart passes if, for every curve and every one of its listed x values, exactly one row is reported and its y is within
TOL of the y-axis range of the true value. The y-axis range is the span between the bottom and top edges of the plot frame.

For analysis only, per_chart.json also records results at other tolerances and the error at every point.
Those extra numbers never affect the reward.
"""
import csv, json, os

APP = os.environ.get("APP_DIR", "/app")
TESTS = os.environ.get("TESTS_DIR", "/tests")
LOGS = os.environ.get("LOGS_DIR", "/logs/verifier")
TOL = 0.02                       # the tolerance that decides the reward: fraction of the y-axis range
REPORT_TOLS = [0.01, 0.02, 0.05] # reported for analysis only

def read_csv(path):
    pts = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
            try: pts.setdefault(row["series"], []).append((float(row["x"]), float(row["y"])))
            except (KeyError, ValueError): pass
    return pts

def check(chart, pred):
    ok = dict.fromkeys(REPORT_TOLS, True); notes = []; detail = {}
    for name, cv in chart["curves"].items():
        rep = pred.get(name, []); errs = []; pts = []
        for xs, yt in cv["points"].items():
            x = float(xs); near = [y for (xr, y) in rep if abs(xr - x) <= 1e-3 * cv["x_range"]]
            errs.append(abs(near[0] - yt) / cv["y_range"] if len(near) == 1 else float("inf"))
            pts.append({"x": x, "true_y": round(yt, 6), "reported_y": near[0] if len(near) == 1 else None,
                        "error_pct": round(100 * errs[-1], 3) if errs[-1] != float("inf") else None})
        good = {t: sum(e <= t for e in errs) for t in REPORT_TOLS}
        for t in REPORT_TOLS:
            if good[t] != len(errs): ok[t] = False
        finite = sorted(e for e in errs if e != float("inf"))
        detail[name] = {"points": len(errs), "within_tolerance": good[TOL], "missing_or_repeated": len(errs) - len(finite),
                        "worst_error_pct": round(100 * finite[-1], 2) if finite else None,
                        "median_error_pct": round(100 * finite[len(finite) // 2], 2) if finite else None, "per_point": pts}
        notes.append(f"{name}: {good[TOL]}/{len(errs)}")
    return ok[TOL], "; ".join(notes), ok, detail

def main():
    truth = json.load(open(os.path.join(TESTS, "truth.json"))); results = {}
    for cid, chart in truth.items():
        path = os.path.join(APP, "output", f"{cid}.csv"); at, detail = dict.fromkeys(REPORT_TOLS, False), {}
        if not os.path.exists(path): ok, note = False, "no output file"
        else:
            try: ok, note, at, detail = check(chart, read_csv(path))
            except Exception as e: ok, note = False, f"could not score: {e!r}"
        results[cid] = {"feature": chart["feature"], "passed": bool(ok), "detail": note,
                        "passed_at_tolerance_pct": {f"{100 * t:g}": bool(v) for t, v in at.items()}, "curves": detail}
        print(f"{'PASS' if ok else 'FAIL'}  {cid}  [{chart['feature']}]  {note}")
    n = sum(r["passed"] for r in results.values()); reward = 1 if n == len(results) else 0
    os.makedirs(LOGS, exist_ok=True)
    json.dump(results, open(os.path.join(LOGS, "per_chart.json"), "w"), indent=1)
    open(os.path.join(LOGS, "reward.txt"), "w").write(f"{reward}\n")
    print(f"\n{n}/{len(results)} charts passed, reward {reward}")

if __name__ == "__main__":
    main()
