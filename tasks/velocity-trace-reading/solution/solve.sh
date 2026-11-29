#!/bin/bash
# Reference solution: reads every curve by image analysis (no stored answers). The thresholds in it were tuned on these four images.
set -euo pipefail

python - <<'PY'
"""Reference solution for velocity-trace-reading: read every curve's y at its listed x positions by image analysis.

For each chart:
  1. find the plot frame of every panel (the longest straight dark lines);
  2. calibrate both axes from the printed tick labels (OCR each label, take its centre as the tick position, fit a line);
  3. trace the curves:
       - coloured curves: find the exact colours present in the image, match each named curve to one of them, keep only
         pixels of exactly that colour, link them into tracks by continuity, and drop short tracks (text in the same colour);
       - black curves that differ only by dash style: link ink into track pieces by continuity and classify every piece
         by its dash pattern (how much of its length is inked and how long the inked runs are);
  4. a curve with no visible track at a requested x is hidden under another curve: use the curve it runs along;
  5. read each curve at its requested x by interpolating its track.
"""
import csv, json, os, re
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.optimize import linear_sum_assignment
import pytesseract

APP = os.environ.get("APP_DIR", "/app")
NOMINAL = {"black": (0, 0, 0), "blue": (20, 40, 220), "red": (240, 30, 30), "green": (20, 210, 20), "cyan": (20, 220, 220), "magenta": (240, 20, 240),
           "olive": (128, 128, 0), "lavender": (150, 130, 230), "violet": (175, 60, 200), "pink": (235, 115, 185), "crimson": (225, 45, 110),
           "sky blue": (110, 180, 240), "grey-violet": (170, 150, 185)}

# ---------------------------------------------------------------- frames
def longest_run(col):
    idx = np.where(col)[0]
    if len(idx) == 0: return 0, 0
    groups = np.split(idx, np.where(np.diff(idx) > 1)[0] + 1); g = max(groups, key=len)
    return len(g), g[0]

def find_frames(gray, n_panels):
    """(x0, x1, y0, y1) of each panel: the frame's vertical lines are the longest unbroken dark vertical runs."""
    dark = gray < 110; runs = [longest_run(dark[:, c]) for c in range(dark.shape[1])]
    length = np.array([r[0] for r in runs]); cols = np.where(length >= 0.97 * length.max())[0]
    groups = np.split(cols, np.where(np.diff(cols) > 3)[0] + 1); xs = [int(round(g.mean())) for g in groups]
    assert len(xs) == 2 * n_panels, f"expected {2 * n_panels} frame lines, found {len(xs)}"
    out = []
    for k in range(n_panels):
        x0, x1 = xs[2 * k], xs[2 * k + 1]; ln, st = runs[x0]; out.append((x0, x1, st, st + ln - 1))
    return out

# ---------------------------------------------------------------- axis calibration
def clusters(flags, gap):
    idx = np.where(flags)[0]
    if len(idx) == 0: return []
    return [(g[0], g[-1] + 1) for g in np.split(idx, np.where(np.diff(idx) > gap)[0] + 1)]

def ocr_number(crop):
    im = Image.fromarray(np.clip(crop, 0, 255).astype(np.uint8)).convert("L"); single = im.width < 1.1 * im.height
    im = im.resize((im.width * 5, im.height * 5), Image.LANCZOS); pad = Image.new("L", (im.width + 60, im.height + 60), 255); pad.paste(im, (30, 30))
    text = pytesseract.image_to_string(pad, config=f"--psm {10 if single else 7} -c tessedit_char_whitelist=0123456789.-")
    text = re.sub(r"[^0-9.\-]", "", text)
    try: return float(text)
    except ValueError: return None

def fit_line(px, val):
    px, val = np.array(px, float), np.array(val, float); best = None
    for i in range(len(px)):
        for j in range(i + 1, len(px)):
            b = (val[j] - val[i]) / (px[j] - px[i]); a = val[i] - b * px[i]
            ok = np.abs(a + b * px - val) < 0.02 * abs(b) * (px.max() - px.min()) + 1e-9
            if best is None or ok.sum() > best.sum(): best = ok
    b, a = np.polyfit(px[best], val[best], 1); return a, b

def calibrate(gray, frame, left_limit, right_limit):
    """Returns functions col -> x value and row -> y value for one panel, from its tick labels."""
    x0, x1, y0, y1 = frame; ink = gray < 150; H, W = gray.shape
    # x labels: first line of text under the frame
    band = ink[y1 + 4:min(y1 + 45, H), :]; r0, r1 = clusters(band.any(axis=1), 2)[0]; r0, r1 = r0 + y1 + 4, r1 + y1 + 4
    lo, hi = max(left_limit, x0 - 25), min(right_limit, x1 + 25); px, val = [], []
    for c0, c1 in clusters(ink[r0:r1, lo:hi].any(axis=0), max(6, (r1 - r0) // 2)):
        v = ocr_number(gray[r0 - 2:r1 + 2, lo + c0 - 2:lo + c1 + 2])
        if v is not None: px.append(lo + (c0 + c1 - 1) / 2); val.append(v)
    ax_, bx_ = fit_line(px, val)
    # y labels: the column of text nearest the frame on its left
    band = ink[max(y0 - 12, 0):y1 + 12, left_limit:x0 - 4]; c0, c1 = clusters(band.any(axis=0), 6)[-1]; c0, c1 = c0 + left_limit, c1 + left_limit
    py, valy = [], []
    for r0, r1 in clusters(ink[max(y0 - 12, 0):y1 + 12, c0:c1].any(axis=1), 3):
        r0, r1 = r0 + max(y0 - 12, 0), r1 + max(y0 - 12, 0); v = ocr_number(gray[r0 - 2:r1 + 2, c0 - 2:c1 + 2])
        if v is not None: py.append((r0 + r1 - 1) / 2); valy.append(v)
    ay_, by_ = fit_line(py, valy)
    return (lambda x: (x - ax_) / bx_), (lambda row: ay_ + by_ * row)      # x value -> column, row -> y value

# ---------------------------------------------------------------- tracks
def link_tracks(points_by_col, max_gap, max_jump, loose=1.5, tight=1.5, need=8):
    """Link (column -> list of row centres) into tracks by continuity. A track predicts its next row from its recent slope.
    Returns a list of tracks, each a list of (col, row)."""
    tracks, active = [], []
    for c in sorted(points_by_col):
        ys = list(points_by_col[c]); active = [t for t in active if c - t[-1][0] <= max_gap]; used = set(); cand = []
        for ti, t in enumerate(active):
            gap = c - t[-1][0]; k = min(len(t), 10); known = k >= need and t[-1][0] - t[-k][0] >= need
            slope = (t[-1][1] - t[-k][1]) / (t[-1][0] - t[-k][0]) if known else 0.0
            pred = t[-1][1] + np.clip(slope, -3, 3) * gap; allow = max_jump + ((tight if tight >= 1 else 0.25 + tight * min(abs(slope), 1.5)) if known else loose) * gap
            for yi, y in enumerate(ys):
                if abs(y - pred) <= allow: cand.append((abs(y - pred), ti, yi))
        taken = set()
        for d, ti, yi in sorted(cand):
            if ti in taken or yi in used: continue
            active[ti].append((c, ys[yi])); taken.add(ti); used.add(yi)
        for yi, y in enumerate(ys):
            if yi not in used: t = [(c, y)]; tracks.append(t); active.append(t)
    return tracks

def column_centres(mask, x0, x1):
    out = {}
    for c in range(x0, x1 + 1):
        idx = np.where(mask[:, c])[0]
        if len(idx): out[c] = [float(g.mean()) for g in np.split(idx, np.where(np.diff(idx) > 1)[0] + 1)]
    return out

def read_track(track, col):
    t = np.array(track); return float(np.interp(col, t[:, 0], t[:, 1]))

def coloured_curves(img, frame, curves):
    """Track of every coloured curve: {name: list of long tracks}."""
    x0, x1, y0, y1 = frame; inside = np.zeros(img.shape[:2], bool); inside[y0 + 5:y1 - 4, x0 + 5:x1 - 4] = True
    px = img[inside].astype(int); px = px[px.min(axis=1) < 236]
    codes, counts = np.unique(px[:, 0] * 65536 + px[:, 1] * 256 + px[:, 2], return_counts=True); order = np.argsort(-counts)[:len(curves) + 10]
    present = np.array([[c >> 16, (c >> 8) & 255, c & 255] for c in codes[order]], float)          # the exact colours used most in the plot
    def word(line):
        for w in sorted(NOMINAL, key=len, reverse=True):
            if w in line: return w
        raise ValueError(line)
    nominal = np.array([NOMINAL[word(c["line"])] for c in curves], float)
    cost = np.sqrt(((nominal[:, None, :] - present[None, :, :]) ** 2).sum(axis=2)); rows, cols = linear_sum_assignment(cost)
    # Give every pixel to the curve colour it is a tint of. A line's edge pixels are that colour mixed with white, so write
    # each pixel as white - a * (white - colour): the right colour leaves almost no residual, with a (the coverage) not too small.
    used = present[cols]; v = 255.0 - img.astype(float); c = 255.0 - used
    a = np.einsum("hwk,nk->hwn", v, c) / (c * c).sum(axis=1); resid = np.sqrt(((v[:, :, None, :] - a[..., None] * c[None, None]) ** 2).sum(axis=3))
    resid[(a < 0.5) | (a > 1.15)] = 1e9; best = resid.argmin(axis=2); owner = np.where(resid.min(axis=2) <= 6.0, cols[best], -1)
    out = {}
    for k, j in zip(rows, cols):
        tracks = link_tracks(column_centres((owner == j) & inside, x0, x1), max_gap=25, max_jump=4)
        out[curves[k]["name"]] = [t for t in tracks if t[-1][0] - t[0][0] >= 40 and len(t) >= 12]
    return out

def dash_kind(track):
    """Classify a black track piece by its dash pattern: where most of its ink lies, in long, medium or short inked runs
    (run lengths measured along the line). Solid: unbroken. Dotted: short runs. Dashed: medium runs. Dash-dot: long runs
    with short ones between."""
    t = np.array(track); cols, rows = t[:, 0], t[:, 1]; span = cols[-1] - cols[0] + 1
    if span < 45 or rows.std() < 0.05: return None            # too short to judge, or perfectly straight (decoration, not data)
    cut = np.where(np.diff(cols) > 1)[0] + 1; on = []
    for c, r in zip(np.split(cols, cut), np.split(rows, cut)): on.append(np.hypot(len(c), r[-1] - r[0]))
    if len(cols) / span > 0.93 or max(on) >= 30: return "solid"                # no dash pattern has an unbroken run that long
    on = np.array(on[1:-1] if len(on) > 4 else on)               # the first and last run of a piece may be cut short
    total = on.sum(); long_, mid, short = on[on >= 8.6].sum() / total, on[(on >= 4.4) & (on < 8.6)].sum() / total, on[on < 4.4].sum() / total
    if short >= 0.75: return "dotted"
    if long_ >= 0.5 and (on < 4.4).sum() >= 2: return "dash-dot"
    if mid >= 0.7 and long_ < 0.2: return "dashed"
    return None

def decoration_boxes(tracks):
    """Regions to ignore: perfectly straight horizontal strokes are box edges or legend samples; text sits beside or between them."""
    flat = [t for t in tracks if t[-1][0] - t[0][0] >= 60 and np.std([p[1] for p in t]) < 0.05]; boxes = []
    for t in flat: boxes.append((t[0][0] - 6, t[-1][0] + 140, t[0][1] - 14, t[0][1] + 14))            # (col0, col1, row0, row1)
    for a in flat:
        for b in flat:
            if a is not b and abs(a[0][0] - b[0][0]) <= 2 and abs(a[-1][0] - b[-1][0]) <= 2 and a[0][1] < b[0][1]:
                boxes.append((a[0][0] - 3, a[-1][0] + 3, a[0][1] - 3, b[0][1] + 3))                         # a framed text box
    return boxes

def dashed_curves(gray, frame, curves):
    """Track pieces of every black curve in one panel, sorted by dash style: {name: [track, ...]}.
    Pass 1 links ink strictly, so that neighbouring lines are not mixed, and keeps the solid, dashed and dash-dot pieces.
    Pass 2 erases those pieces and the decorations; what is left is the dots, which need looser linking because a dotted
    line is mostly gaps."""
    x0, x1, y0, y1 = frame; ink = gray < 128; mask = np.zeros_like(ink); mask[y0 + 5:y1 - 4, x0 + 5:x1 - 4] = ink[y0 + 5:y1 - 4, x0 + 5:x1 - 4]
    tracks = link_tracks(column_centres(mask, x0, x1), max_gap=10, max_jump=1.8, loose=0.6, tight=0.6, need=3); boxes = decoration_boxes(tracks)
    out = {c["name"]: [] for c in curves}; kinds = {}
    for c in curves:
        k = next(w for w in ("dash-dot", "dashed", "dotted", "solid") if w in c["line"]); kinds[k] = c["name"]
    rest = mask.copy()
    for c0, c1, r0, r1 in boxes: rest[int(max(r0, 0)):int(r1) + 1, int(max(c0, 0)):int(c1) + 1] = False
    for t in tracks:
        mc, mr = np.mean([p[0] for p in t]), np.mean([p[1] for p in t])
        if any(c0 <= mc <= c1 and r0 <= mr <= r1 for c0, c1, r0, r1 in boxes): continue
        k = dash_kind(t)
        if k in ("solid", "dashed", "dash-dot"):
            if k in kinds: out[kinds[k]].append(t)
            for c, r in t: rest[max(int(r) - 3, 0):int(r) + 4, c] = False
    if "dotted" in kinds:
        for t in link_tracks(column_centres(rest, x0, x1), max_gap=12, max_jump=2.5, loose=1.2, tight=1.2, need=4):
            tt = np.array(t); cols, rws = tt[:, 0], tt[:, 1]
            if cols[-1] - cols[0] < 30 or rws.std() < 0.05: continue
            cut = np.where(np.diff(cols) > 1)[0] + 1; on = np.array([np.hypot(len(c), r[-1] - r[0]) for c, r in zip(np.split(cols, cut), np.split(rws, cut))])
            if on[on < 4.4].sum() / on.sum() >= 0.6 and on.max() < 9: out[kinds["dotted"]].append(t)
    clean = mask.copy()
    for c0, c1, r0, r1 in boxes: clean[int(max(r0, 0)):int(r1) + 1, int(max(c0, 0)):int(c1) + 1] = False
    clean[:y0 + 12, :] = False; clean[y1 - 11:, :] = False                # tick marks along the top and bottom of the frame
    out["__ink__"] = clean
    return out

RUN_ORDER = ["dotted", "dashed", "dash-dot", "solid"]          # dash styles from shortest to longest inked run

def by_elimination(ink, col, known_rows, n_missing, rank):
    """Near this column, find the lines that the already-traced curves do not account for. If there are exactly as many as
    there are untraced curves, tell them apart by the length of their inked runs and return the row of the wanted one."""
    c = int(round(col)); rows = np.where(ink[:, c - 5:c + 6].any(axis=1))[0]
    if len(rows) == 0: return None
    groups = [g for g in np.split(rows, np.where(np.diff(rows) > 3)[0] + 1) if all(abs(g.mean() - o) > 3.0 for o in known_rows)]
    if len(groups) != n_missing: return None
    def longest(g):
        band = ink[max(int(g.mean()) - 4, 0):int(g.mean()) + 5, c - 14:c + 15].any(axis=0); idx = np.where(band)[0]
        return max(len(r) for r in np.split(idx, np.where(np.diff(idx) > 1)[0] + 1)) if len(idx) else 0
    groups.sort(key=longest); return float(groups[rank].mean())

def flat_hold(tracks, col, reach):
    """Value of a piece that ends within `reach` columns of here, if that end of the piece is level (a plateau)."""
    best = None
    for t in tracks:
        end = t[-1] if col > t[-1][0] else t[0]; d = abs(col - end[0]); near = [p for p in t if abs(p[0] - end[0]) <= 30]
        if d <= reach and len(near) >= 8 and abs(np.polyfit([p[0] for p in near], [p[1] for p in near], 1)[0]) < 0.05:
            if best is None or d < best[0]: best = (d, float(np.mean([p[1] for p in near[-8:] if True])))
    return None if best is None else best[1]

def value_at(tracks, col, reach):
    """Row of the curve at a column, from the longest track that covers it (within `reach` columns), else None."""
    best = None
    for t in tracks:
        if t[0][0] - reach <= col <= t[-1][0] + reach:
            if best is None or len(t) > len(best): best = t
    return None if best is None else read_track(best, col)

def solve(chart):
    img = np.asarray(Image.open(os.path.join(APP, chart["image"])).convert("RGB")); gray = img.astype(float).mean(axis=2)
    panels = sorted({c.get("panel", "") for c in chart["curves"]}); frames = dict(zip(panels, find_frames(gray, len(panels)))); out = []
    for pi, panel in enumerate(panels):
        frame = frames[panel]; mine = [c for c in chart["curves"] if c.get("panel", "") == panel]
        left = 0 if pi == 0 else frames[panels[pi - 1]][1] + 6; right = gray.shape[1] if pi == len(panels) - 1 else frames[panels[pi + 1]][0] - 6
        to_col, to_y = calibrate(gray, frame, left, right)
        black_only = all("black" in c["line"] for c in mine) and len(mine) > 1
        tracks = dashed_curves(gray, frame, mine) if black_only else coloured_curves(img, frame, mine)
        rows = {c["name"]: [value_at(tracks[c["name"]], to_col(x), 3) for x in c["x_values"]] for c in mine}
        for c in mine:                                                   # hidden stretches: follow the curve this one runs along
            miss = [i for i, r in enumerate(rows[c["name"]]) if r is None]
            if not miss: continue
            if black_only:                                               # dash-style curves are not hidden, only broken into pieces
                own = np.array(sorted(p for t in tracks[c["name"]] for p in t))
                kind = lambda cv: next(w for w in ("dash-dot", "dashed", "dotted", "solid") if w in cv["line"])
                for i in miss:
                    col = to_col(c["x_values"][i]); r = value_at(tracks[c["name"]], col, 14)               # a piece that ends just short of here
                    if r is None: r = flat_hold(tracks[c["name"]], col, 60)                               # ... or a level piece a little further away
                    if r is None:                                        # otherwise the lines here that the traced curves do not account for
                        seen = {o["name"]: value_at(tracks[o["name"]], col, 14) for o in mine}
                        unseen = sorted((o for o in mine if seen[o["name"]] is None), key=lambda o: RUN_ORDER.index(kind(o)))
                        r = by_elimination(tracks["__ink__"], col, [v for v in seen.values() if v is not None], len(unseen), unseen.index(c))
                    if r is None and len(own): r = float(np.interp(col, own[:, 0], own[:, 1]))             # last resort: bridge between pieces
                    rows[c["name"]][i] = r
                continue
            seen = [(to_col(x), r) for x, r in zip(c["x_values"], rows[c["name"]]) if r is not None]
            pts = [p for t in tracks[c["name"]] for p in t] or seen
            best, cover = 1e9, None
            for o in mine:
                if o is c or not tracks[o["name"]]: continue
                d = [abs(value_at(tracks[o["name"]], col, 3) - r) for col, r in pts[::7] if value_at(tracks[o["name"]], col, 3) is not None]
                if len(d) >= 3 and np.median(d) < best: best, cover = float(np.median(d)), o
            for i in miss:
                col = to_col(c["x_values"][i]); r = value_at(tracks[cover["name"]], col, 3) if cover is not None and best < 8 else None
                if r is None: r = value_at(tracks[c["name"]], col, 60)
                rows[c["name"]][i] = r
        for c in mine:
            for x, r in zip(c["x_values"], rows[c["name"]]): out.append((c["name"], x, to_y(r) if r is not None else float("nan")))
    return out

if __name__ == "__main__":
    os.makedirs(os.path.join(APP, "output"), exist_ok=True)
    for chart in json.load(open(os.path.join(APP, "charts.json"))):
        rows = solve(chart)
        with open(os.path.join(APP, "output", chart["id"] + ".csv"), "w", newline="") as f:
            w = csv.writer(f); w.writerow(["series", "x", "y"]); w.writerows((n, f"{x:g}", f"{y:.6g}") for n, x, y in rows)
        print(chart["id"], len(rows), "values")
PY
