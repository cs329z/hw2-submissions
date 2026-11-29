"""Mutation matrix for the verifier.

Runs tests/test_outputs.py against:
  * the reference package             -> must pass everything
  * the independent model (alt_model)  -> must pass everything (a differently built solution)
  * the shipped package (all deviations) -> must fail
  * the reference plus each single deviation -> must fail (i.e. fixing all but one is not enough)

usage: python tools/check_deviations.py [--jobs N] [names...]
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import make_buggy                                   # noqa: E402

WORK = os.environ.get("VARIANT_DIR") or os.path.join(tempfile.gettempdir(), "hx_variants")
VERIFIER = os.path.join(ROOT, "tests", "test_outputs.py")


def run(app_dir, bench=False):
    details = os.path.join(app_dir, "details.json")
    command = [sys.executable, "-B", VERIFIER, "--app", app_dir, "--details", details]
    proc = subprocess.run(command if bench else command + ["--no-bench"], capture_output=True, text=True)
    with open(details, encoding="utf-8") as handle:
        info = json.load(handle)
    failed = [s["name"] for s in info["scenarios"] if not s["passed"]]
    if bench:
        for result in info["bench"]:
            print("      bench %s: %s" % (result["session"], json.dumps({k: v for k, v in result.items() if k != "session"})))
    return proc.returncode, failed, len(info["scenarios"]), info.get("logs_failed_count", 0), info["logs_total"]


def variant(name, names):
    out = os.path.join(WORK, name)
    make_buggy.build(out, names)
    return run(out)


def alt_variant():
    out = os.path.join(WORK, "ALT")
    pkg = os.path.join(out, "harborx")
    if os.path.isdir(pkg):
        shutil.rmtree(pkg)
    os.makedirs(pkg)
    shutil.copy(os.path.join(HERE, "alt_model.py"), os.path.join(pkg, "__init__.py"))
    return run(out)


def main(argv):
    jobs = int(argv[argv.index("--jobs") + 1]) if "--jobs" in argv else 4
    wanted = [a for a in argv if a in make_buggy.DEVIATIONS]
    os.makedirs(WORK, exist_ok=True)
    ok = True
    if not wanted:
        for label, result in (("reference", variant("REF", [])), ("alt model", alt_variant()),
                              ("shipped", variant("ALL", list(make_buggy.DEVIATIONS)))):
            code, failed, n_scen, logs_failed, n_logs = result
            print("%-10s exit=%d scenarios failed %d/%d, logs failed %d/%d" % (
                label, code, len(failed), n_scen, logs_failed, n_logs))
            if (label == "shipped") == (code == 0):
                ok = False
    names = wanted or list(make_buggy.DEVIATIONS)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        results = list(pool.map(lambda n: variant(n, [n]), names))
    for name, (code, failed, n_scen, logs_failed, n_logs) in zip(names, results):
        flag = "" if code != 0 else "   <-- NOT CAUGHT AT ALL"
        if code == 0:
            ok = False
        print("%-4s %-11s scen %2d  logs %3d/%d  %s%s" % (
            name, make_buggy.DEVIATIONS[name][0], len(failed), logs_failed, n_logs, ",".join(failed)[:70], flag))
    print("OK" if ok else "PROBLEMS")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
