"""Rule 20 evidence: which engines pass the bench part of the verifier.

  * reference                         -> pass
  * shipped code                      -> fail (events differ)
  * alternative efficient design      -> pass (no change stamps, linear stop scan, level totals
                                         summed from the queues, exposure summed per owner)
  * independent naive model (alt)     -> fail: right events on the logs, far too slow on the bench

usage: python tools/check_bench.py
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check_deviations                                   # noqa: E402
import make_buggy                                         # noqa: E402
import perf_variants                                      # noqa: E402

ALTERNATIVE = [edit for name in ("no change stamps (publish recomputed every command)",
                                 "stops scanned linearly on every trade",
                                 "level totals summed from the queue when needed",
                                 "open quantity summed over the owner's own orders")
               for edit in perf_variants.VARIANTS[name]]


def main():
    work = check_deviations.WORK
    os.makedirs(work, exist_ok=True)
    ok = True
    make_buggy.build(os.path.join(work, "B-REF"), [])
    make_buggy.build(os.path.join(work, "B-ALL"), list(make_buggy.DEVIATIONS))
    alt_design = os.path.join(work, "B-DESIGN")
    make_buggy.build(alt_design, [])
    for filename, old, new in ALTERNATIVE:
        path = os.path.join(alt_design, "harborx", filename)
        text = open(path, encoding="utf-8").read()
        assert text.count(old) == 1, (filename, old[:50])
        open(path, "w", encoding="utf-8").write(text.replace(old, new))
    naive = os.path.join(work, "B-NAIVE", "harborx")
    if os.path.isdir(naive):
        shutil.rmtree(naive)
    os.makedirs(naive)
    shutil.copy(os.path.join(HERE, "alt_model.py"), os.path.join(naive, "__init__.py"))
    for label, folder, should_pass in (("reference", "B-REF", True), ("shipped", "B-ALL", False),
                                       ("alternative efficient design", "B-DESIGN", True),
                                       ("independent naive model", "B-NAIVE", False)):
        print("%s (expected to %s):" % (label, "pass" if should_pass else "fail"))
        code, failed, n_scen, logs_failed, n_logs = check_deviations.run(os.path.join(work, folder), bench=True)
        print("      exit=%d, scenarios failed %d/%d, logs failed %d/%d" % (code, len(failed), n_scen, logs_failed, n_logs))
        ok = ok and ((code == 0) == should_pass)
    print("OK" if ok else "PROBLEMS")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
