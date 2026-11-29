"""Author-time script: regenerate environment/ samples + pending files and tests/expected/. Not used at runtime."""
import sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "tests"))
from txlog_gen import make_log, rows_to_csv

env = HERE / "environment" / "exports"
for name, seed in [("reg01", 11), ("reg02", 12), ("reg03", 13)]:
    b, rows = make_log(seed, n_sales=None, n_clocks=1)  # CLOCK is rare: exactly one per sample
    (env / "samples" / f"{name}.txl").write_bytes(b)
    (env / "samples" / f"{name}.csv").write_text(rows_to_csv(rows))
for name, seed in [("reg04", 21), ("reg05", 22), ("reg06", 23), ("reg07", 24)]:
    b, rows = make_log(seed, n_sales=None)
    (env / "pending" / f"{name}.txl").write_bytes(b)
    (HERE / "tests" / "expected" / f"{name}.csv").write_text(rows_to_csv(rows))
print("ok")
