"""Differential test: reference `harborx` against the independent model on random logs.

usage: python tools/difftest.py [n_logs] [first_seed]
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "solution"))

from alt_model import Exchange as Alt          # noqa: E402
from fuzz import FUZZ_CONFIGS, gen_log, run_log    # noqa: E402
from harborx import Exchange as Ref            # noqa: E402


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    first = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    bad = 0
    kinds = {}
    for seed in range(first, first + n):
        cfg = FUZZ_CONFIGS[seed % len(FUZZ_CONFIGS)]
        cmds = gen_log(seed, cfg, Ref)
        plain = run_log(Ref, cfg, cmds, fail_over=False)
        try:
            runs = {"ref+failover": run_log(Ref, cfg, cmds), "alt+failover": run_log(Alt, cfg, cmds),
                    "alt": run_log(Alt, cfg, cmds, fail_over=False)}
        except Exception as exc:                          # noqa: BLE001
            runs = {"exception %r" % (exc,): []}
        for events in plain:
            for event in events or []:
                key = event["type"] + ":" + str(event.get("reason", ""))
                kinds[key] = kinds.get(key, 0) + 1
        for label, got in runs.items():
            if got != plain:
                bad += 1
                step = next((i for i, (a, b) in enumerate(zip(plain, got)) if a != b), len(got))
                if bad <= 3:
                    print("MISMATCH", label, "seed", seed, "step", step, json.dumps(cmds[step]) if step < len(cmds) else "")
                    if step < len(got):
                        print("  ref  :", json.dumps(plain[step]))
                        print("  other:", json.dumps(got[step]))
                    print("  previous commands:")
                    for c in cmds[max(0, step - 6):step]:
                        print("   ", json.dumps(c))
                break
    print("logs:", n, "mismatching logs:", bad)
    if "-v" in sys.argv:
        for key in sorted(kinds):
            print("  %-34s %d" % (key, kinds[key]))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
