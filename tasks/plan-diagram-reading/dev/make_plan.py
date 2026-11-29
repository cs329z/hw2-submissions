"""Draw the project plan diagram and write the task list and answer key (dev only).

    python dev/make_plan.py

Fixed seed (chosen by dev/select_diagram.py). The diagram is drawn by Graphviz `dot`;
the PNG is committed, so the task does not need Graphviz at run time.
"""

import csv
import json
import random
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = 468

NAMES = ["Sign lease", "Floor plan", "Hire movers", "Order desks", "Order chairs", "Network design", "Buy switches",
         "Pull cables", "Install power", "Paint walls", "Lay carpet", "Build desks", "Set up Wi-Fi", "Server room",
         "Move servers", "Phone lines", "Door badges", "Fire inspection", "Pack old office", "Label crates",
         "Move crates", "Unpack teams", "Test network", "Kitchen fit-out", "Signage", "Clean-up", "Staff briefing",
         "Opening day", "Order phones", "Book lift", "Recycle bins", "Plant delivery", "Printer setup", "Desk labels",
         "Order blinds", "Coffee machine", "Mail room", "Parking passes", "Key handover", "First-aid kits",
         "Install blinds", "Safety signs", "Guest Wi-Fi", "Meeting rooms", "Order lockers", "Snack supply"]
LAYERS = [7, 8, 8, 8, 8, 7]       # tasks per stage, 46 in all
IN_ARROWS = [2, 2, 3, 3]          # how many arrows are drawn into a task (repeats of the same arrow collapse)
BACK_WEIGHTS = [0.6, 0.28, 0.12]  # how often an arrow comes from 1, 2 or 3 stages back
NODESEP = 0.6                     # gap between boxes of one stage, in inches
RANKSEP = 2.2                     # gap between stages, in inches
MARGIN = "0.12,0.08"              # white space inside a box, in inches (sideways, up and down)


def build(R):
    order = list(range(len(NAMES)))
    codes = [f"T{i + 1:02d}" for i in order]
    R.shuffle(codes)                      # codes carry no information about the position
    layers, k = [], 0
    for size in LAYERS:
        layers.append(list(range(k, k + size)))
        k += size
    edges = set()
    for li in range(1, len(layers)):
        for node in layers[li]:
            for _ in range(R.choice(IN_ARROWS)):
                back = R.choices([1, 2, 3], BACK_WEIGHTS)[0]
                src_layer = max(0, li - back)
                edges.add((R.choice(layers[src_layer]), node))
    for li in range(len(layers) - 1):     # every task except the last stage leads somewhere
        for node in layers[li]:
            if not any(a == node for a, _ in edges):
                edges.add((node, R.choice(layers[li + 1])))
    return codes, layers, sorted(edges)


def main(seed=SEED, root=ROOT):
    ROOT = root
    codes, layers, edges = build(random.Random(seed))
    lines = ["digraph plan {", "  rankdir=LR; splines=true; nodesep=" + str(NODESEP) + "; ranksep=" + str(RANKSEP) + "; dpi=110; bgcolor=white;",
             '  node [shape=box, style="rounded", fontname="DejaVu Sans", fontsize=13, margin="' + MARGIN + '"];',
             "  edge [arrowsize=0.8, penwidth=1.3];"]
    for i, name in enumerate(NAMES):
        lines.append(f'  n{i} [label="{codes[i]}\\n{name}"];')
    for layer in layers:
        lines.append("  { rank=same; " + " ".join(f"n{i};" for i in layer) + " }")
    for a, b in edges:
        lines.append(f"  n{a} -> n{b};")
    lines.append("}")
    dot = ROOT / "dev" / "plan.dot"
    dot.write_text("\n".join(lines) + "\n")
    out = ROOT / "environment" / "plan" / "plan.png"
    subprocess.run(["dot", "-Tpng", str(dot), "-o", str(out)], check=True)
    from PIL import Image
    Image.open(out).convert("RGB").save(out)        # plain RGB, no transparency
    with open(ROOT / "environment" / "plan" / "tasks.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["task", "name"])
        for code, name in sorted(zip(codes, NAMES)):
            w.writerow([code, name])
    key = {codes[i]: sorted(codes[a] for a, b in edges if b == i) for i in range(len(NAMES))}
    (ROOT / "tests" / "answer_key.json").write_text(json.dumps(dict(sorted(key.items())), indent=1))
    print(len(NAMES), "tasks", len(edges), "arrows")


if __name__ == "__main__":
    main()
