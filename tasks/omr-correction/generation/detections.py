"""Ground-truth symbol list from the colour-tagged LilyPond render.

Every engraved symbol was drawn in a unique colour: red channel = class code
(scores.TAGS), green/blue = per-symbol counter. This module turns such a
render into a list of symbols with exact boxes in clean-render pixel
coordinates. Run inside the generator image (numpy + PIL).

usage: python detections.py TAGGED.png SCORE_NAME OUT.json
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict

import numpy as np
from PIL import Image

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import scores  # noqa: E402

CODE2CLASS = {v: k for k, v in scores.TAGS.items()}


def outline(mask: np.ndarray, x_off: int = 0, y_off: int = 0, cap: int = 96) -> list[list[int]]:
    """Edge pixels of a symbol (leftmost/rightmost per row, top/bottom per
    column), subsampled. Mapping these through the scan geometry gives the
    tight box a detector would draw around the warped glyph."""
    pts = set()
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return []
    for y in np.unique(ys):
        row = xs[ys == y]
        pts.add((int(row.min()), int(y)))
        pts.add((int(row.max()) + 1, int(y)))
    for x in np.unique(xs):
        col = ys[xs == x]
        pts.add((int(x), int(col.min())))
        pts.add((int(x), int(col.max()) + 1))
    pts = sorted(pts)
    step = max(1, len(pts) // cap)
    return [[x + x_off, y + y_off] for x, y in pts[::step]] + [[x + x_off, y + y_off] for x, y in pts[-1:]]


def components(mask: np.ndarray) -> list[tuple[int, int, int, int, int]]:
    """4-connected components of a boolean mask -> (x0, y0, x1, y1, n_pixels)."""
    seen = np.zeros_like(mask, bool)
    out = []
    ys, xs = np.nonzero(mask)
    for y, x in zip(ys, xs):
        if seen[y, x]:
            continue
        stack, pts = [(y, x)], []
        seen[y, x] = True
        while stack:
            cy, cx = stack.pop()
            pts.append((cy, cx))
            for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if 0 <= ny < mask.shape[0] and 0 <= nx < mask.shape[1] and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        p = np.array(pts)
        out.append((int(p[:, 1].min()), int(p[:, 0].min()), int(p[:, 1].max()) + 1, int(p[:, 0].max()) + 1, len(p)))
    return out


def extract(path: str, name: str) -> dict:
    rgb = np.asarray(Image.open(path).convert("RGB")).astype(np.int32)
    h, w, _ = rgb.shape
    key = (rgb[..., 0] << 16) | (rgb[..., 1] << 8) | rgb[..., 2]
    codes = set(CODE2CLASS)
    groups: dict[int, list] = defaultdict(list)
    flat = key.reshape(-1)
    uniq, counts = np.unique(flat, return_counts=True)
    for k, c in zip(uniq, counts):
        r = int(k) >> 16
        g = (int(k) >> 8) & 0xFF
        # real symbols carry a small counter (green = counter // 256); blends of
        # an edge pixel with white push green far above that
        if r in codes and c >= 4 and g <= 8 and int(k) != 0xFFFFFF:
            groups[int(k)] = []
    # each counter value was assigned to exactly one symbol: where several
    # colours share a counter (blends of overlapping symbols), keep the one
    # with the most pixels
    best: dict[int, tuple[int, int]] = {}
    for k, c in zip(uniq, counts):
        if int(k) in groups:
            ctr = int(k) & 0xFFFF
            if ctr not in best or c > best[ctr][1]:
                best[ctr] = (int(k), int(c))
    groups = {k: [] for k, _ in best.values()}
    outlines = {}
    for k in groups:
        m = key == k
        ys, xs = np.nonzero(m)
        groups[k] = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
        b = groups[k]
        outlines[k] = outline(m[b[1]:b[3], b[0]:b[2]], b[0], b[1])

    symbols, staves = [], []
    for k, box in groups.items():
        cls = CODE2CLASS[k >> 16]
        if cls == "staff":
            # LilyPond colours the staff before line-breaking, so all systems
            # share one colour: split the line rows into groups of five.
            mask = key == k
            rows = np.nonzero(mask.any(axis=1))[0]
            lines, cur = [], [rows[0]]
            for y in rows[1:]:
                if y - cur[-1] > 2:
                    lines.append(cur)
                    cur = []
                cur.append(y)
            lines.append(cur)
            assert len(lines) % 5 == 0, len(lines)
            for si in range(len(lines) // 5):
                band = lines[si * 5: si * 5 + 5]
                y0, y1 = band[0][0] - 1, band[-1][-1] + 2
                sub = mask[y0:y1]
                xs_on = np.nonzero(sub.any(axis=0))[0]
                x0, x1 = int(xs_on.min()), int(xs_on.max()) + 1
                samples = []
                for x in range(x0 + 4, x1 - 4, 12):
                    col = sub[:, max(x0, x - 2): x + 3].any(axis=1)
                    runs, start = [], None
                    for y, on in enumerate(list(col) + [False]):
                        if on and start is None:
                            start = y
                        elif not on and start is not None:
                            runs.append(y0 + (start + y - 1) / 2)
                            start = None
                    if len(runs) == 5:
                        samples.append([x, sorted(runs, reverse=True)])  # L1 (bottom) first
                staves.append({"box": [x0, int(y0), x1, int(y1)], "samples": samples})
            continue
        if cls in ("key_flat", "key_sharp", "key_natural", "timesig"):
            # one grob, several glyphs: split into connected pieces
            sub = key[box[1]:box[3], box[0]:box[2]] == k
            parts = [p for p in components(sub) if p[4] >= 6]
            for p in parts:
                pb = [box[0] + p[0], box[1] + p[1], box[0] + p[2], box[1] + p[3]]
                submask = (key == k)[pb[1]:pb[3], pb[0]:pb[2]]
                symbols.append({"class": cls, "box": pb, "outline": outline(submask, pb[0], pb[1])})
            continue
        symbols.append({"class": cls, "box": box, "outline": outlines[k]})

    staves.sort(key=lambda s: s["box"][1])
    spacing = float(np.median([np.median(-np.diff([y for y in s["samples"][len(s["samples"]) // 2][1]]))
                               for s in staves]))

    def system_of(b):
        cy = (b[1] + b[3]) / 2
        best, bd = 0, 1e9
        for i, st in enumerate(staves):
            top, bot = st["box"][1], st["box"][3]
            d = 0 if top <= cy <= bot else min(abs(cy - top), abs(cy - bot))
            if cy > bot:  # lyrics/text below a staff belong to it
                d *= 0.5
            if d < bd:
                best, bd = i, d
        return best + 1

    for sym in symbols:
        sym["system"] = system_of(sym["box"])
    symbols.sort(key=lambda s: (s["system"], s["box"][0], s["box"][1]))

    # labels that need the score: lyric syllables (reading order), time-signature digits, title
    sc = scores.SCORES[name]
    sylls = [lyr.rstrip("-") for _, m in scores.measures_of(sc) for (_, _, _, lyr) in m if lyr is not None]
    lyr_syms = [s for s in symbols if s["class"] == "lyric"]
    assert len(lyr_syms) == len(sylls), (name, len(lyr_syms), len(sylls))
    for s, t in zip(lyr_syms, sylls):
        s["text"] = t
    for s in symbols:
        if s["class"] == "title":
            s["text"] = sc["title"]
    # time signature: fragments above the staff's middle line form the
    # numerator, below it the denominator; one glyph across it is common time
    num, den = sc["segments"][0]["time"]
    for sysno in sorted({s["system"] for s in symbols if s["class"] == "timesig"}):
        frags = [s for s in symbols if s["class"] == "timesig" and s["system"] == sysno]
        st = staves[sysno - 1]
        cx = np.mean([(f["box"][0] + f["box"][2]) / 2 for f in frags])
        sm = min(st["samples"], key=lambda t: abs(t[0] - cx))[1]
        mid = sm[2]
        up = [f for f in frags if f["box"][3] <= mid + 2]
        lo = [f for f in frags if f["box"][1] >= mid - 2]
        merged = []
        if up and lo and len(up) + len(lo) == len(frags):
            for grp, txt in ((up, str(num)), (lo, str(den))):
                merged.append({"class": "timesig", "system": sysno, "text": txt,
                               "outline": [p for f in grp for p in f["outline"]],
                               "box": [min(f["box"][0] for f in grp), min(f["box"][1] for f in grp),
                                       max(f["box"][2] for f in grp), max(f["box"][3] for f in grp)]})
        else:
            merged.append({"class": "timesig", "system": sysno, "outline": [p for f in frags for p in f["outline"]],
                           "text": "C" if (num, den) == (4, 4) else f"{num}/{den}",
                           "box": [min(f["box"][0] for f in frags), min(f["box"][1] for f in frags),
                                   max(f["box"][2] for f in frags), max(f["box"][3] for f in frags)]})
        symbols = [s for s in symbols if not (s["class"] == "timesig" and s["system"] == sysno)] + merged
    symbols.sort(key=lambda s: (s["system"], s["box"][0], s["box"][1]))
    n_heads = sum(s["class"].startswith("notehead") for s in symbols)
    n_notes = sum(p != scores.R for _, m in scores.measures_of(sc) for (p, _, _, _) in m)
    assert n_heads == n_notes, (name, n_heads, n_notes)
    return {"size": [w, h], "spacing": spacing, "symbols": symbols, "staves": staves}


if __name__ == "__main__":
    out = extract(sys.argv[1], sys.argv[2])
    with open(sys.argv[3], "w") as f:
        json.dump(out, f)
    counts = defaultdict(int)
    for s in out["symbols"]:
        counts[s["class"]] += 1
    print(sys.argv[2], len(out["symbols"]), "symbols,", len(out["staves"]), "staves, spacing",
          round(out["spacing"], 1), dict(sorted(counts.items())))
