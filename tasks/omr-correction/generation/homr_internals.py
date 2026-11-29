"""Run homr on a scan and also dump its internal evidence.

usage: python homr_internals.py score.png

Writes score.musicxml exactly as `homr score.png` does (the patches below only
observe; they never change what homr computes), plus score.internals.json:

  staves    homr's staff-line grid per system (bottom line first), in scan pixels
  segments  connected components of homr's segmentation network (segnet) masks,
            by segnet's own coarse classes: notehead, stem_or_rest,
            clef_key_or_accidental; plus homr's detected bar lines. Boxes in
            scan pixels
  decoder   per system, every symbol homr's transformer emitted, in order, with
            its image position (the same one homr writes as imgpos) and the
            decoder's top-3 probabilities for each output head (rhythm, pitch,
            lift = accidental)

Nothing here is derived from the ground truth: it is all homr's own output.
"""

import json
import sys

import cv2
import numpy as np
from homr import main as hm
from homr.transformer import decoder_inference as di

CAPTURE: dict = {"decoder": []}


def softmax(v: np.ndarray) -> np.ndarray:
    v = v.astype(np.float64)
    e = np.exp(v - v.max())
    return e / e.sum()


# --- decoder: record the distribution behind every greedy pick -------------
_orig_generate = di.ScoreDecoder.generate


def generate(self, start_tokens, nonote_tokens, **kw):
    steps = []
    io = self.io_binding
    real_get = io.get_outputs

    def get_outputs():
        outs = real_get()
        rec = {}
        for name, idx, inv in (("rhythm", 0, self.inv_rhythm_vocab),
                               ("pitch", 1, self.inv_pitch_vocab),
                               ("lift", 2, self.inv_lift_vocab)):
            p = softmax(outs[idx].numpy()[0, -1, :])
            top = np.argsort(-p)[:3]
            rec[name] = [[inv[int(t)], round(float(p[t]), 3)] for t in top]
        steps.append(rec)
        return outs

    io.get_outputs = get_outputs
    try:
        syms = _orig_generate(self, start_tokens, nonote_tokens, **kw)
    finally:
        io.get_outputs = real_get
    CAPTURE["decoder"].append((syms, steps[: len(syms)]))
    return syms


di.ScoreDecoder.generate = generate

# --- segmentation + staves --------------------------------------------------
_orig_load = hm.load_and_preprocess_predictions
_orig_predict = hm.predict_symbols
_orig_detect_staff = hm.detect_staff
_orig_bar_lines = hm.detect_bar_lines


def load_and_preprocess_predictions(*a, **kw):
    predictions, debug, to_input = _orig_load(*a, **kw)
    CAPTURE["predictions"], CAPTURE["to_input"] = predictions, to_input
    return predictions, debug, to_input


def predict_symbols(*a, **kw):
    s = _orig_predict(*a, **kw)
    CAPTURE["symbols"] = s
    return s


def detect_bar_lines(*a, **kw):
    b = _orig_bar_lines(*a, **kw)
    CAPTURE["bar_lines"] = b
    return b


def detect_staff(*a, **kw):
    staffs = _orig_detect_staff(*a, **kw)
    CAPTURE["staffs"] = staffs
    return staffs


hm.load_and_preprocess_predictions = load_and_preprocess_predictions
hm.predict_symbols = predict_symbols
hm.detect_bar_lines = detect_bar_lines
hm.detect_staff = detect_staff


def poly_box(m, pts) -> list[float]:
    q = np.array([m((float(x), float(y))) for x, y in pts])
    return [round(float(q[:, 0].min()), 1), round(float(q[:, 1].min()), 1),
            round(float(q[:, 0].max()), 1), round(float(q[:, 1].max()), 1)]


def dump(png: str) -> None:
    m = CAPTURE["to_input"]
    out: dict = {"image_size": list(cv2.imread(png).shape[1::-1])}

    staves = sorted(CAPTURE["staffs"], key=lambda s: s.min_y)
    out["staves"] = []
    for i, st in enumerate(staves, 1):
        lines = [[] for _ in range(5)]
        for p in st.grid[:: max(1, len(st.grid) // 40)] + [st.grid[-1]]:
            for li, y in enumerate(sorted(p.y, reverse=True)[:5]):
                x, yy = m((p.x, y))
                lines[li].append([round(x, 1), round(yy, 1)])
        out["staves"].append({"system": i, "lines_bottom_to_top": lines})
    centres = [np.mean([y for _, y in s["lines_bottom_to_top"][2]]) for s in out["staves"]]

    def system_of(cy: float) -> int:
        return int(np.argmin([abs(cy - c) for c in centres])) + 1

    segs = []
    pred = CAPTURE["predictions"]
    # homr's bar-line boxes (its own grouping of stem_or_rest pixels)
    for it in CAPTURE.get("bar_lines", []):
        b = it.box
        pts = cv2.boxPoints(b) if len(b) == 3 else [(b[0], b[1]), (b[2], b[3])]
        segs.append(("bar_line", poly_box(m, pts)))
    # connected components of segnet's raw class masks; a small vertical close
    # rejoins strokes the staff lines cut into dashes
    for cls, mask, close in (("notehead", pred.notehead, (3, 3)),
                             ("stem_or_rest", pred.stems_rest, (1, 9)),
                             ("clef_key_or_accidental", pred.clefs_keys, (3, 9))):
        a = (mask > 0).astype(np.uint8)
        a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, close))
        n, _, stats, _ = cv2.connectedComponentsWithStats(a, 8)
        for k in range(1, n):
            x, y, w, h, area = stats[k]
            if area < 15:
                continue
            segs.append((cls, poly_box(m, [(x, y), (x + w, y + h)])))
    segs = [(c, b) for c, b in segs if b[2] - b[0] >= 1 and b[3] - b[1] >= 1]
    rows = []
    for c, b in segs:
        cy = (b[1] + b[3]) / 2
        rows.append({"system": system_of(cy), "class": c, "box": b})
    rows.sort(key=lambda r: (r["system"], r["box"][0], r["box"][1]))
    for i, r in enumerate(rows):
        r["id"] = i
    out["segments"] = [{k: r[k] for k in ("id", "system", "class", "box")} for r in rows]

    dec = []
    for si, (syms, steps) in enumerate(CAPTURE["decoder"], 1):
        toks = []
        for j, (s, st) in enumerate(zip(syms, steps)):
            xy = s.image_coordinates
            toks.append({
                "i": j, "rhythm": s.rhythm, "pitch": s.pitch, "lift": s.lift,
                "pos": None if xy is None else [round(float(xy[0]), 1), round(float(xy[1]), 1)],
                "top3": st,
            })
        dec.append({"system": si, "symbols": toks})
    out["decoder"] = dec
    json.dump(out, open(png.rsplit(".", 1)[0] + ".internals.json", "w"), indent=0)


if __name__ == "__main__":
    png = sys.argv[1]
    sys.argv = ["homr", png]
    hm.main()
    dump(png)
