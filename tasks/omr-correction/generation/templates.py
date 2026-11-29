"""Cut symbol templates for omr-match out of the CLEAN (undegraded) renders.

usage: python templates.py OUT_DIR NAME:CLEAN.png:SYMBOLS.json [...]

One template per (class, label): the median-sized instance across the given
scores, cropped from the clean black render with a 2 px border. The templates
are clean while the scans are curled, bled and noisy, so matching is a useful
but imperfect second opinion.
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

KEEP = {
    "notehead_filled", "notehead_hollow", "accidental_sharp", "accidental_flat", "accidental_natural",
    "key_flat", "key_sharp", "key_natural", "clef_G", "clef_F", "rest_quarter", "rest_eighth",
    "rest_half", "rest_16th", "flag_8th", "flag_16th", "dot", "tuplet_number",
    "barline_single", "barline_double", "barline_final",
}
NAME = {  # template file name = what omr-match prints
    "notehead_filled": "notehead-filled", "notehead_hollow": "notehead-hollow",
    "accidental_sharp": "sharp", "accidental_flat": "flat", "accidental_natural": "natural",
    "key_flat": "flat", "key_sharp": "sharp", "key_natural": "natural",
    "clef_G": "clef-G", "clef_F": "clef-F", "rest_quarter": "rest-quarter", "rest_eighth": "rest-eighth",
    "rest_half": "rest-half", "rest_16th": "rest-16th", "flag_8th": "flag-8th", "flag_16th": "flag-16th",
    "dot": "dot", "tuplet_number": "tuplet-3", "barline_single": "barline-single",
    "barline_double": "barline-double", "barline_final": "barline-final",
}


def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    found: dict[str, list] = {}
    for spec in sys.argv[2:]:
        _, png, js = spec.split(":")
        img = np.asarray(Image.open(png).convert("L"))
        for s in json.load(open(js))["symbols"]:
            if s["class"] not in KEEP:
                continue
            x0, y0, x1, y1 = s["box"]
            crop = img[max(0, y0 - 2): y1 + 2, max(0, x0 - 2): x1 + 2]
            found.setdefault(NAME[s["class"]], []).append(crop)
    for name, crops in sorted(found.items()):
        areas = [c.shape[0] * c.shape[1] for c in crops]
        crop = crops[int(np.argsort(areas)[len(areas) // 2])]
        Image.fromarray(crop).save(out / f"{name}.png")
    print("templates:", ", ".join(sorted(found)))


if __name__ == "__main__":
    main()
