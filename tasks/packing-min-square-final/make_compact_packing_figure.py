"""Draw a compact report figure from the task data and saved oracle plan.

Run from the repository root with uv run python
tasks/packing-min-square-final/make_compact_packing_figure.py.
"""
from pathlib import Path
import json
import tomllib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
TASK = ROOT / "tasks/packing-min-square-final"
problem = json.loads((TASK / "environment/problem.json").read_text())
baseline = json.loads((TASK / "environment/baseline.json").read_text())
oracle_path = next((TASK / "artifacts/packing-min-square-final-oracle").glob("*/verifier/submitted-plan.json"))
oracle = json.loads(oracle_path.read_text())
metrics = json.loads((oracle_path.parent / "metrics.json").read_text())
budget_minutes = tomllib.loads((TASK / "task.toml").read_text())["agent"]["timeout_sec"] / 60
target = problem["full_credit_side_mm"]
parts = {p["type"]: np.array(p["polygon"], dtype=float) for p in problem["parts"]}
instances = {p["id"]: p["type"] for p in problem["instances"]}
colors = {"cable-clip": "#82A8D0", "fork-bracket": "#83B7BA", "stepped-link": "#BA8AB3"}


def polygons(plan):
    result = []
    for row in plan["placements"]:
        angle = np.deg2rad(row["theta_deg"])
        c, s = np.cos(angle), np.sin(angle)
        rotation = np.array([[c, -s], [s, c]])
        kind = instances[row["id"]]
        vertices = parts[kind] @ rotation.T + [row["x"], row["y"]]
        result.append((kind, vertices))
    return result


plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "pdf.fonttype": 42})
fig = plt.figure(figsize=(6.5, 1.45), facecolor="white")
# Wide part key plus equal-sized layout axes. Identical limits preserve scale.
key = fig.add_axes([.005, .18, .39, .72])
key.set_xlim(-5, 275)
key.set_ylim(-22, 95)
key.set_aspect("equal")
key.axis("off")
for kind, offset, label in [("cable-clip", 0, "4 clips"),
                             ("fork-bracket", 95, "3 brackets"),
                             ("stepped-link", 190, "5 plates")]:
    vertices = parts[kind].copy()
    vertices[:, 0] += offset
    key.add_patch(Polygon(vertices, facecolor=colors[kind], edgecolor="#4D5964", linewidth=.55))
    key.text(offset + np.ptp(parts[kind][:, 0]) / 2, -12, label, ha="center", va="center", fontsize=7.5)
fig.text(.018, .91, "12 rigid parts", weight="bold", fontsize=8.5)

for plan, rect, title in [(baseline, [.435, .19, .24, .67], "Baseline 219.300 mm"),
                           (oracle, [.735, .19, .24, .67], f"Oracle {metrics['occupied_square_side_mm']:.4f} mm")]:
    ax = fig.add_axes(rect)
    polys = polygons(plan)
    vertices = np.concatenate([v for _, v in polys])
    lower = vertices.min(axis=0)
    side = float(np.max(np.ptp(vertices, axis=0)))
    expected = problem["baseline_side_mm"] if plan is baseline else metrics["side_mm"]
    assert abs(side - expected) < 1e-5
    ax.add_patch(Rectangle((0, 0), 219.3, 219.3, facecolor="#F4F6F8", edgecolor="#CDD3D9", linewidth=.6))
    for kind, v in polys:
        ax.add_patch(Polygon(v - lower, facecolor=colors[kind], edgecolor="#53616B", linewidth=.3))
    ax.add_patch(Rectangle((0, 0), 214.5, 214.5, fill=False, edgecolor="#172B3A", linewidth=.7, linestyle=(0, (3, 2))))
    ax.set_xlim(-2, 221.3)
    ax.set_ylim(-2, 221.3)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, fontsize=7.7, weight="bold", pad=4)
fig.text(.713, .515, "→", ha="center", va="center", fontsize=15, color="#15518C")
fig.text(.018, .10, "All 12 parts   Rigid rotation + translation   Pairwise gap ≥ 0.1 mm   Same scale",
         fontsize=7, color="#394958")
fig.text(.018, .02, f"Minimize square side S   Target S ≤ {target:g} mm (dashed)   {budget_minutes:g} minutes   Save verified progress",
         fontsize=7, color="#394958")
fig.savefig(OUT / "packing-compact-baseline-oracle.png", dpi=350)
fig.savefig(OUT / "packing-compact-baseline-oracle.pdf")
plt.close(fig)
print("Created compact PNG and vector PDF from the recorded layouts.")
