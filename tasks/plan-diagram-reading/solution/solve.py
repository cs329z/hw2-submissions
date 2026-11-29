#!/usr/bin/env python3
"""Reference solution: read the arrows of the plan diagram from its pixels.

Nothing here knows which arrows exist. The steps are:
  1. find the task boxes and read the name inside each one (OCR, matched to tasks.csv);
  2. take the boxes away, so that only arrow lines and arrowheads are left;
  3. find the arrowheads (the only places near a box where the ink is thicker than a line) and
     take them away too, remembering where they were;
  4. thin every line to one pixel and cut the result into pieces at the points where lines meet;
  5. walk along the pieces from box to box. Where lines meet, a walk continues along the piece
     that continues the same smooth curve, so crossing lines are not mixed up, while lines that
     merely join on their way into (or out of) the same box are each followed;
  6. the end of a walk that has an arrowhead is the later task.

Honest limits. The settings below were tuned on diagrams drawn by the same generator in an
earlier, smaller layout (34 tasks). The diagram of this task is the first one (see
dev/select_diagram.py) that passes the two clarity rules and that this method reads completely.
It is not a general diagram reader: on 52 diagrams of the smaller layout it found 3208 of 3325
arrows (96%), invented 82, and read 6 diagrams without any mistake. In the layout of this task,
two of the first 500 diagrams passed the clarity rules; it read one of them completely (this
one) and made mistakes on the other.

Usage: solve.py [plan_dir] [output_csv]
"""

import csv
import difflib
import math
import sys
from pathlib import Path

import cv2
import numpy as np
import pytesseract
from PIL import Image
from skimage.morphology import skeletonize

SMOOTH = 1.6         # pixels: two pieces belong to one line if one smooth curve fits both this closely
REACH = 45           # pixels of each piece, counted from the meeting point, used for that fit
GAP = 30             # pixels: two loose line ends facing each other this close are one line
RAY = 40             # pixels: a line end pointing through an arrowhead at a box this close ends there
BARE = 20            # pixels: the same without an arrowhead in between (the start of a line)


def find_boxes(gray, names):
    """Return [(code, mask, inside)]: mask covers the box including its border, inside only its interior."""
    white = (gray > 200).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(white, connectivity=4)
    found = []
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if not (90 < w < 260 and 45 < h < 90 and area > 0.75 * w * h):
            continue
        crop = Image.fromarray(gray[y + 6:y + h - 6, x + 8:x + w - 8])
        crop = crop.resize((crop.width * 3, crop.height * 3), Image.LANCZOS)
        text = " ".join(pytesseract.image_to_string(crop, config="--psm 6").split())
        outline, _ = cv2.findContours((labels == i).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        solid = np.zeros_like(white)
        cv2.drawContours(solid, outline, -1, 1, cv2.FILLED)                 # interior, including the letters
        mask = cv2.dilate(solid, np.ones((9, 9), np.uint8)).astype(bool)   # plus the rounded border line
        found.append((text, mask, solid.astype(bool)))

    # Give every box the task whose "code name" label is most like the text read in it. The best
    # matches are fixed first and each task is used once, so one badly read box cannot take another's name.
    def likeness(text, name):
        return difflib.SequenceMatcher(None, f"{names[name]} {name}".lower(), text.lower()).ratio()
    scores = sorted(((likeness(text, name), k, name) for k, (text, _, _) in enumerate(found) for name in names), reverse=True)
    code_of, taken = {}, set()
    for _, k, name in scores:
        if k not in code_of and name not in taken:
            code_of[k] = names[name]
            taken.add(name)
    return [(code_of[k], mask, solid) for k, (_, mask, solid) in enumerate(found) if k in code_of]


def order_pixels(piece):
    """Pixels of a one-pixel-wide open curve, in order from one end to the other."""
    pts = set(map(tuple, piece))
    def neighbours(p):
        return [(p[0] + dy, p[1] + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                if (dy or dx) and (p[0] + dy, p[1] + dx) in pts]
    ends = [p for p in pts if len(neighbours(p)) == 1] or [next(iter(pts))]
    path, seen = [ends[0]], {ends[0]}
    while True:
        nxt = [q for q in neighbours(path[-1]) if q not in seen]
        if not nxt:
            return path
        # prefer the 4-connected neighbour so the walk does not skip a pixel
        nxt.sort(key=lambda q: abs(q[0] - path[-1][0]) + abs(q[1] - path[-1][1]))
        path.append(nxt[0])
        seen.add(nxt[0])


def read_arrows(image_path, names, debug=None):
    gray = np.asarray(Image.open(image_path).convert("L"))
    boxes = find_boxes(gray, names)
    box_at = np.zeros(gray.shape, np.int32)          # 0 = no box, k = inside box number k (1-based)
    inside = np.zeros(gray.shape, bool)
    for k, (_, mask, solid) in enumerate(boxes, start=1):
        box_at[mask] = k
        inside |= solid
    ink = (gray < 160) & (box_at == 0)

    # Arrowheads: the only places near a box where the ink is thick enough to hold a 5 x 5 square.
    # The box borders are kept for this step, because the tip of an arrowhead sits on the border.
    thick = cv2.morphologyEx(((gray < 160) & ~inside).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(thick, connectivity=8)
    near_box = cv2.dilate((box_at > 0).astype(np.uint8), np.ones((41, 41), np.uint8)).astype(bool)
    heads = np.zeros(gray.shape, np.uint8)
    for i in range(1, n):
        blob = labels == i
        if stats[i][4] >= 25 and (blob & near_box).any():
            heads |= blob.astype(np.uint8)
    heads = cv2.dilate(heads, np.ones((5, 5), np.uint8)).astype(bool)

    # Thin the lines (without the arrowheads) to one pixel and cut them into pieces where lines meet.
    skeleton = skeletonize(ink & ~heads)
    neighbours = cv2.filter2D(skeleton.astype(np.uint8), -1, np.ones((3, 3), np.float32), borderType=cv2.BORDER_CONSTANT) - 1
    meeting = cv2.dilate((skeleton & (neighbours >= 3)).astype(np.uint8), np.ones((9, 9), np.uint8))
    # a scrap of line too short to have a direction, caught between two meeting points, joins them into one
    meeting = meeting.astype(bool)
    while True:
        n_piece, piece_labels, piece_stats, _ = cv2.connectedComponentsWithStats(
            (skeleton & ~meeting).astype(np.uint8), connectivity=8)
        scraps = np.isin(piece_labels, [k for k in range(1, n_piece) if piece_stats[k][4] < 4])
        if not scraps.any():
            break
        meeting |= scraps
    n_meet, meet_labels = cv2.connectedComponents(meeting.astype(np.uint8), connectivity=8)

    def where_it_points(pts):
        """Follow the piece straight on beyond its end. Returns (box code, has arrowhead) if that
        runs into a box within RAY pixels, else (None, False)."""
        p = pts[0]
        back = pts[min(8, len(pts) - 1)]
        step = (p - back) / (np.linalg.norm(p - back) + 1e-9)
        on_head = []
        for t in range(0, RAY + 1):
            y, x = int(round(p[0] + step[0] * t)), int(round(p[1] + step[1] * t))
            if not (1 <= y < gray.shape[0] - 1 and 1 <= x < gray.shape[1] - 1):
                break
            hit = box_at[y - 1:y + 2, x - 1:x + 2].max()
            if hit:
                head = sum(on_head) >= 3                    # the way into the box runs through an arrowhead
                return (boxes[hit - 1][0], head) if (t <= BARE or head) else (None, False)
            on_head.append(bool(heads[y, x]))
        return None, False

    # every piece has two ends
    ends = []
    for k in range(1, n_piece):
        path = order_pixels(np.argwhere(piece_labels == k))
        if len(path) < 3:
            continue
        for pts in (path, path[::-1]):
            p = pts[0]
            meet = int(meet_labels[max(0, p[0] - 1):p[0] + 2, max(0, p[1] - 1):p[1] + 2].max())   # touching it
            arr = np.array(pts[:REACH], float)
            box, head = where_it_points(arr)
            ends.append({"piece": k, "point": p, "pts": arr, "length": len(pts), "meet": meet, "box": box, "head": head})
    other_end = {}
    for a, b in zip(ends[0::2], ends[1::2]):
        other_end[id(a)], other_end[id(b)] = b, a
    def direction(points):
        v = points[-1] - points[0]
        return v / (np.linalg.norm(v) + 1e-9)

    # A line that brushes past someone else's arrowhead gets cut there. Two loose ends that face each
    # other across a small gap are treated as meeting, so the walk can step across.
    loose = [e for e in ends if not e["meet"] and e["box"] is None]
    for a in loose:
        for b in loose:
            gap = b["pts"][0] - a["pts"][0]
            if a["meet"] or b["meet"] or a["piece"] >= b["piece"] or not 0 < np.linalg.norm(gap) < GAP:
                continue
            out_a, out_b = -direction(a["pts"][:10]), -direction(b["pts"][:10])
            toward = gap / np.linalg.norm(gap)
            if np.dot(out_a, toward) > 0.94 and np.dot(out_b, -toward) > 0.94:
                n_meet += 1
                a["meet"] = b["meet"] = n_meet

    arms = {}
    for e in ends:
        if e["meet"]:
            arms.setdefault(e["meet"], []).append(e)

    def reach(e):
        """Points of arm e going away from its meeting point. A short piece is lengthened through
        the next meeting points along whichever piece goes most nearly straight on."""
        points, current, used = [e["pts"]], e, {e["piece"]}
        while sum(map(len, points)) < REACH:
            far = other_end[id(current)]
            if not far["meet"]:
                break
            going = direction(far["pts"][:10][::-1])            # travel direction on arrival at the far end
            options = [(float(np.dot(going, direction(o["pts"][:10]))), o) for o in arms[far["meet"]]
                       if o is not far and o["piece"] not in used]
            if not options or max(options, key=lambda t: t[0])[0] < 0.9:    # nothing within about 25 degrees
                break
            current = max(options, key=lambda t: t[0])[1]
            used.add(current["piece"])
            points.append(current["pts"])
        return np.vstack(points)[:REACH]

    def misfit(a, b):
        """How badly one smooth curve fits the two pieces a and b together (pixels); inf if they
        leave the meeting point on the same side and so cannot be one line passing through."""
        pa, pb = reach(a), reach(b)
        both = np.vstack([pa, pb])
        centred = both - both.mean(0)
        axis = np.linalg.svd(centred, full_matrices=False)[2][0]
        along, across = centred @ axis, centred @ np.array([-axis[1], axis[0]])
        ta, tb = along[:len(pa)], along[len(pa):]
        if not (ta.max() < tb.min() or tb.max() < ta.min()):
            return math.inf
        shorter = min(len(pa), len(pb))
        if shorter < 12:
            # too short for a curve fit: compare directions instead (15 degrees of bend count as 1 pixel)
            bend = math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(-direction(pa[:10]), direction(pb[:10])))))))
            return bend / 15
        degree = 3 if shorter >= 25 else 2
        error = (np.polyval(np.polyfit(along, across, degree), along) - across) ** 2
        # judge each piece by its own points, so that a long piece cannot hide a short one that does not fit
        return float(np.sqrt(max(error[:len(pa)].mean(), error[len(pa):].mean())))

    passes = {}          # id(arm) -> arms a walk may continue into
    for group in arms.values():
        pairs = sorted((misfit(a, b), i, j) for i, a in enumerate(group) for j, b in enumerate(group) if i < j)
        pairs = [(c, i, j) for c, i, j in pairs if c < SMOOTH]
        linked = set()
        for c, i, j in pairs:                       # best-fitting pairs first: lines that cross
            if i not in linked and j not in linked:
                linked |= {i, j}
                passes.setdefault(id(group[i]), []).append(group[j])
                passes.setdefault(id(group[j]), []).append(group[i])
        for c, i, j in pairs:                       # then pieces still unexplained: lines that join
            if (i in linked) != (j in linked):
                linked |= {i, j}
                passes.setdefault(id(group[i]), []).append(group[j])
                passes.setdefault(id(group[j]), []).append(group[i])

    def ends_here(e):
        """A line ends at this end if it points into a box and does not carry on past a meeting point."""
        return e["box"] is not None and not (e["meet"] and passes.get(id(e)))

    arrows, routes = set(), {}

    def walk(arrival, start, visited):
        if ends_here(arrival) and arrival["box"] != start["box"]:
            if arrival["head"] and not start["head"]:
                arrows.add((start["box"], arrival["box"]))
                routes.setdefault((start["box"], arrival["box"]), visited)
            elif start["head"] and not arrival["head"]:
                arrows.add((arrival["box"], start["box"]))
                routes.setdefault((arrival["box"], start["box"]), visited)
        if arrival["meet"]:
            for nxt in passes.get(id(arrival), []):
                if nxt["piece"] not in visited:
                    walk(other_end[id(nxt)], start, visited | {nxt["piece"]})

    for e in ends:
        if ends_here(e):
            walk(other_end[id(e)], e, {e["piece"]})
    if debug is not None:
        debug.update(boxes=boxes, heads=heads, skeleton=skeleton, meeting=meeting, ends=ends, arms=arms,
                     routes=routes, piece_labels=piece_labels, misfit=misfit, passes=passes, ends_here=ends_here)
    return arrows


def main():
    plan = Path(sys.argv[1] if len(sys.argv) > 1 else "/app/plan")
    out = Path(sys.argv[2] if len(sys.argv) > 2 else "/app/output/prerequisites.csv")
    with open(plan / "tasks.csv") as f:
        names = {row["name"]: row["task"] for row in csv.DictReader(f)}
    arrows = read_arrows(plan / "plan.png", names)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["task", "prerequisites"])
        for code in sorted(names.values()):
            writer.writerow([code, " ".join(sorted(a for a, b in arrows if b == code))])
    print(f"read {len(arrows)} arrows; wrote {out}")


if __name__ == "__main__":
    main()
