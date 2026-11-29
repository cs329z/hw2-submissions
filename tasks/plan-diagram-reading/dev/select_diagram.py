"""Choose the seed of the diagram (dev only):  python dev/select_diagram.py

Diagrams are drawn for seeds 1, 2, 3, ... and the first one that passes all
three checks below is used. Nothing else about the diagram is chosen by hand.

  1. Every arrowhead stands alone. If two arrowheads touch or overlap, a reader
     could fairly argue about how many arrows there are.
  2. No two arrows run on top of each other for more than SHARED pixels. Lines
     may cross, and may leave a box side by side, but they must not look like
     one line for a long stretch.
  3. The reference solution (solution/solve.py) reads every arrow correctly, so
     the task is known to be solvable from the pixels alone.

Checks 1 and 2 are about fairness to whoever reads the diagram; check 3 is
about the task being solvable. With the settings in make_plan.py the first seed
that passes is 468 (the run takes about half an hour on two processors).
"""

import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SHARED = 30        # pixels two arrows may stay within CLOSE pixels of each other
CLOSE = 3
DPI = 110
sys.path.insert(0, str(ROOT / "dev"))
sys.path.insert(0, str(ROOT / "solution"))
import make_plan  # noqa: E402
import solve  # noqa: E402


def arrowhead_blobs(png):
    """Areas of the thick ink blobs (arrowheads) outside the task boxes."""
    gray = np.asarray(Image.open(png).convert("L"))
    white = (gray > 200).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(white, connectivity=4)
    inside = np.zeros_like(white)
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if 90 < w < 260 and 45 < h < 90 and area > 0.75 * w * h:       # the inside of a task box
            outline, _ = cv2.findContours((labels == i).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            cv2.drawContours(inside, outline, -1, 1, cv2.FILLED)
    ink = ((gray < 160) & (inside == 0)).astype(np.uint8)
    thick = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))     # lines vanish, arrowheads stay
    n, _, stats, _ = cv2.connectedComponentsWithStats(thick, connectivity=8)
    return sorted(int(stats[i][4]) for i in range(1, n) if stats[i][4] >= 40)


def arrowheads_stand_alone(png, n_arrows):
    areas = arrowhead_blobs(png)
    return len(areas) == n_arrows and areas[-1] <= 1.3 * float(np.median(areas))


def longest_shared_stretch(dot_file):
    """Longest stretch (pixels) over which two arrows of the drawing stay within CLOSE pixels of each other."""
    plain = subprocess.run(["dot", "-Tplain", str(dot_file)], check=True, capture_output=True, text=True).stdout
    curves = []
    for line in plain.splitlines():
        part = line.split()
        if part[0] != "edge":
            continue
        n = int(part[3])
        ctrl = np.array(part[4:4 + 2 * n], float).reshape(n, 2) * DPI
        points = []
        for k in range(0, n - 3, 3):                     # the line is a chain of cubic Bezier pieces
            p0, p1, p2, p3 = ctrl[k:k + 4]
            steps = max(2, int(np.linalg.norm(p3 - p0)))
            t = np.linspace(0, 1, steps, endpoint=False)[:, None]
            points.append((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3)
        curves.append(np.vstack(points))
    worst = 0.0
    for i, a in enumerate(curves):
        step = np.linalg.norm(np.diff(a, axis=0), axis=1).mean()
        for j, b in enumerate(curves):
            if i == j:
                continue
            near = (np.linalg.norm(a[:, None, :] - b[None, :, :], axis=2).min(1) <= CLOSE)
            run = best = 0
            for flag in near:
                run = run + 1 if flag else 0
                best = max(best, run)
            worst = max(worst, best * step)
    return worst


def check(seed, folder):
    for sub in ("dev", "environment/plan", "tests"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    make_plan.main(seed=seed, root=folder)
    key = json.loads((folder / "tests" / "answer_key.json").read_text())
    true = {(a, b) for b, before in key.items() for a in before}
    png = folder / "environment" / "plan" / "plan.png"
    alone = arrowheads_stand_alone(png, len(true))
    shared = longest_shared_stretch(folder / "dev" / "plan.dot") if alone else None
    solved = False
    if alone and shared <= SHARED:
        with open(folder / "environment" / "plan" / "tasks.csv") as f:
            names = {row["name"]: row["task"] for row in csv.DictReader(f)}
        solved = solve.read_arrows(png, names) == true
    return len(true), alone, shared, solved


def main(limit=1000):
    with tempfile.TemporaryDirectory() as tmp:
        for seed in range(1, limit + 1):
            arrows, alone, shared, solved = check(seed, Path(tmp) / str(seed))
            together = "-" if shared is None else f"{shared:.0f} px"
            print(f"seed {seed}: {arrows} arrows, arrowheads stand alone: {alone}, longest stretch two arrows run together: "
                  f"{together}, reference solution reads all: {solved}", flush=True)
            if alone and shared <= SHARED and solved:
                print(f"\nuse SEED = {seed} in dev/make_plan.py")
                return seed
    print("no seed passed")


if __name__ == "__main__":
    main()
