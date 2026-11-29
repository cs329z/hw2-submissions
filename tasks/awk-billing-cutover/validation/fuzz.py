"""Fuzz a port against the legacy gawk batch on generated nights.

usage: python3 fuzz.py <port.py> <n_nights> [start_seed] [profile]
Run inside the awkdev container with /task mounted read-only.
"""
import importlib.util
import os
import random
import shutil
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from multiprocessing import Pool

sys.path.insert(0, "/task/tests")
LEGACY = os.environ.get("LEGACY", "/task/environment/legacy")
import gen_night  # noqa: E402

PORT = sys.argv[1]
N = int(sys.argv[2])
START = int(sys.argv[3]) if len(sys.argv) > 3 else 100000
PROFILE = sys.argv[4] if len(sys.argv) > 4 else "full"


def one(seed):
    rnd = random.Random(seed)
    run = date(2026, 1, 1) + timedelta(days=rnd.randint(0, 1100))
    if os.environ.get("NOV"):            # run dates Oct 14 - Nov 7, around a November change
        run = date(rnd.choice([2026, 2027, 2028]), 10, 14) + timedelta(days=rnd.randint(0, 24))
    if os.environ.get("MAR"):            # run dates Feb 20 - Mar 16, around a March change
        run = date(rnd.choice([2027, 2028]), 2, 20) + timedelta(days=rnd.randint(0, 24))
    prof = PROFILE if PROFILE != "mixed" else ("sample" if seed % 7 == 0 else "full")
    if prof == "sample":
        run = date(2026, 6, rnd.randint(10, 28))
    try:
        files, tags = gen_night.generate(seed, run, prof)
    except Exception as e:
        return seed, run, "GENFAIL %r" % e
    d = tempfile.mkdtemp(dir="/tmp")
    try:
        gen_night.write_night(d + "/in", files)
        subprocess.run(["bash", LEGACY + "/run_nightly.sh", d + "/in", d + "/exp"], check=True,
                       stdout=subprocess.DEVNULL)
        r = subprocess.run([sys.executable, PORT, d + "/in", d + "/got"], capture_output=True, text=True)
        if r.returncode != 0:
            return seed, run, "PORT ERROR " + r.stderr[-800:]
        exp = sorted(os.listdir(d + "/exp"))
        got = sorted(os.listdir(d + "/got")) if os.path.isdir(d + "/got") else []
        if exp != got:
            return seed, run, "FILESET %s vs %s" % (exp, got)
        bad = []
        for fn in exp:
            a = open(d + "/exp/" + fn, "rb").read()
            b = open(d + "/got/" + fn, "rb").read()
            if a != b:
                al, bl = a.split(b"\n"), b.split(b"\n")
                for i in range(max(len(al), len(bl))):
                    x = al[i] if i < len(al) else None
                    y = bl[i] if i < len(bl) else None
                    if x != y:
                        bad.append("%s line %d\n   exp %r\n   got %r" % (fn, i + 1, x, y))
                        break
        return seed, run, "\n".join(bad) if bad else None
    finally:
        shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    fails = genfails = 0
    with Pool(int(os.environ.get("JOBS", "8"))) as p:
        for seed, run, res in p.imap_unordered(one, range(START, START + N)):
            if res and res.startswith("GENFAIL"):
                genfails += 1
                if genfails <= 3:
                    print("seed %d run %s:\n%s" % (seed, run, res), flush=True)
            elif res:
                fails += 1
                if fails <= int(os.environ.get("SHOW", "12")):
                    print("seed %d run %s:\n%s" % (seed, run, res), flush=True)
    print("nights %d  failing %d  generator-failures %d" % (N, fails, genfails))
