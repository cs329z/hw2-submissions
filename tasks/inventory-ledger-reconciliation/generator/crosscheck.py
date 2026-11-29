"""Cross-check the generator's intended outcomes against the reference reconciler.

Run: python3 generator/crosscheck.py [seed ...]   (from the task directory)

For each seed: generate a dataset, run solution/reconcile.py on it, and require
that (1) exactly the transactions the generator intended to be rejected are
rejected, and (2) the final stock matches the generator's simulation exactly.
Also checks that every trap kind was planted at least the minimum number of times.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("reconcile", TASK / "solution" / "reconcile.py")
rec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rec)
sys.path.insert(0, str(Path(__file__).parent))
from generate import FEATURES, SIZES, TRAP_KINDS  # noqa: E402


def check(seed: int, size: str = "small") -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        subprocess.run([sys.executable, "-B", str(TASK / "generator" / "generate.py"),
                        "--seed", str(seed), "--out", str(out), "--size", size],
                       check=True, capture_output=True)
        intended = json.loads((out / "intended.json").read_text())
        final, rejected, backorders = rec.reconcile(out / "data")
    want_rej = {i for i, s in intended["status"].items() if s == "rejected"}
    want_stock = {tuple(k.split(",")): v for k, v in intended["final_stock"].items()}
    want_bo = {k: tuple(v) for k, v in intended["backorders"].items()}
    problems = []
    if backorders != want_bo:
        diff = sorted(k for k in set(backorders) | set(want_bo) if backorders.get(k) != want_bo.get(k))
        problems.append(f"backorders differ: " + ", ".join(
            f"{k}: got {backorders.get(k)} want {want_bo.get(k)}" for k in diff[:6]))
    if set(rejected) != want_rej:
        extra, missing = set(rejected) - want_rej, want_rej - set(rejected)
        problems.append(f"rejected: extra {sorted(extra)[:8]}, missing {sorted(missing)[:8]}")
        for i in sorted(extra | missing)[:8]:
            problems.append(f"   {i}: trap={intended['traps'].get(i)}")
    if final != want_stock:
        diff = {k for k in set(final) | set(want_stock) if final.get(k) != want_stock.get(k)}
        problems.append(f"stock differs on {len(diff)} pairs, e.g. "
                        + ", ".join(f"{k}: got {final.get(k)} want {want_stock.get(k)}"
                                    for k in sorted(diff)[:5]))
    if size == "small":
        counts = intended["counts"]["traps"]
        low = [k for k in TRAP_KINDS if counts.get(k, 0)
               < (1 if k == "tie_transfer_before_receipt" else SIZES[size]["min_traps"])]
        if low:
            problems.append(f"too few traps: {low}")
        feat = intended["features"]
        lowf = [k for k, v in FEATURES.items() if feat.get(k, 0) < v]
        if lowf:
            problems.append(f"too few backorder situations: {lowf}")
    c = intended["counts"]
    print(f"seed {seed:>3} [{size}]: {'OK ' if not problems else 'FAIL'} "
          f"events={c['events']} rows={c['rows']} rejected={len(want_rej)} "
          f"pairs={len(want_stock)} open-backorders={len(want_bo)} "
          f"tie-voids={c['same_timestamp_valid_voids']}")
    for p in problems:
        print("   ", p)
    return not problems


def main() -> None:
    seeds = [int(s) for s in sys.argv[1:]] or list(range(1, 21))
    ok = all([check(s) for s in seeds] + [check(s, "sample") for s in seeds[:5]])
    print("\nALL OK" if ok else "\nMISMATCHES FOUND")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
