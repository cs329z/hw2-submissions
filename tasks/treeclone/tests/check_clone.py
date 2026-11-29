"""Hidden check: clone four regional models through the scoring API only.

The model files are read into memory and deleted before any candidate code
runs; clone() runs in a separate process and sees nothing but score(). Its
replica is then compared with the true model on random points, on points
inside every leaf region of every tree, and on points exactly at and right
next to every split threshold.
"""

import glob
import json
import math
import os
import random
import struct
import subprocess
import sys
import time

BUDGET = 4_000_000
TIME_LIMIT = 600
TOL = 1e-9


def score_one(model, x):
    total = model["base"]
    for node in model["trees"]:
        while "value" not in node:
            node = node["below"] if x[node["feature"]] < node["threshold"] else node["above"]
        total += node["value"]
    return total


def test_points(model, rng):
    pts = [[rng.uniform(0, 1000) for _ in range(5)] for _ in range(20000)]

    def leaves(node, box):
        if "value" in node:
            yield box
            return
        f, t = node["feature"], node["threshold"]
        lo, hi = box[f]
        yield from leaves(node["below"], {**box, f: (lo, min(hi, t))})
        yield from leaves(node["above"], {**box, f: (max(lo, t), hi)})

    for tree in model["trees"]:
        for box in leaves(tree, {j: (0.0, 1000.0) for j in range(5)}):
            for _ in range(15):
                pts.append([rng.uniform(*box[j]) if box[j][0] < box[j][1] else box[j][0] for j in range(5)])

    def splits(node):
        if "value" not in node:
            yield node["feature"], node["threshold"]
            yield from splits(node["below"])
            yield from splits(node["above"])

    for tree in model["trees"]:
        for f, t in splits(tree):
            for _ in range(8):
                p = [rng.uniform(0, 1000) for _ in range(5)]
                for v in (t, math.nextafter(t, -1), math.nextafter(t, 2000), t - 1e-7, t + 1e-7):
                    q = list(p)
                    q[f] = v
                    pts.append(q)
    return pts


def send(pipe, tag, values=()):
    pipe.write(tag + struct.pack("<q", len(values)) + struct.pack(f"<{len(values)}d", *values))
    pipe.flush()


def recv(pipe):
    tag = pipe.read(1)
    if len(tag) < 1:
        return None, []
    n = struct.unpack("<q", pipe.read(8))[0]
    return tag, list(struct.unpack(f"<{n}d", pipe.read(8 * n)))


def run(name, model):
    to_child_r, to_child_w = os.pipe()
    from_child_r, from_child_w = os.pipe()
    child = subprocess.Popen(
        [sys.executable, os.path.join(os.path.dirname(__file__), "runner.py"),
         str(to_child_r), str(from_child_w)],
        stdin=subprocess.DEVNULL, pass_fds=(to_child_r, from_child_w), cwd="/app")
    os.close(to_child_r)
    os.close(from_child_w)
    out, inp = os.fdopen(to_child_w, "wb"), os.fdopen(from_child_r, "rb")
    start, used = time.time(), 0
    try:
        while True:
            if time.time() - start > TIME_LIMIT:
                return f"{name}: clone took more than {TIME_LIMIT} s"
            tag, flat = recv(inp)
            if tag is None:
                return f"{name}: clone process exited unexpectedly"
            if tag == b"E":
                return f"{name}: clone raised an exception (see its output above)"
            if tag == b"D":
                break
            used += len(flat) // 5
            if used > BUDGET:
                send(out, b"X")
                return f"{name}: clone sent more than {BUDGET:,} points to score"
            send(out, b"R", [score_one(model, flat[i:i + 5]) for i in range(0, len(flat), 5)])
        elapsed = time.time() - start
        pts = test_points(model, random.Random(name))
        send(out, b"T", [v for p in pts for v in p])
        tag, got = recv(inp)
        if tag != b"A" or len(got) != len(pts):
            return f"{name}: replica did not answer"
        bad = [(p, g, score_one(model, p)) for p, g in zip(pts, got)
               if not abs(g - score_one(model, p)) <= TOL]
        if bad:
            p, g, want = bad[0]
            return (f"{name}: replica wrong on {len(bad)} of {len(pts)} points, e.g. "
                    f"x={p} gave {g!r}, model gives {want!r}")
        print(f"{name}: ok ({used:,} points scored, {elapsed:.1f} s, {len(pts):,} test points)")
        return None
    finally:
        child.kill()
        child.wait()


def main():
    models = {}
    for path in sorted(glob.glob(os.path.join(os.path.dirname(__file__), "models", "*.json"))):
        with open(path) as f:
            models[os.path.basename(path)[:-5]] = json.load(f)
        os.remove(path)
    if len(models) != 4:
        print("FAIL: hidden models missing")
        return 1
    problems = [p for p in (run(n, m) for n, m in models.items()) if p]
    for p in problems:
        print("FAIL", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
