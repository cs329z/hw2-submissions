"""Render whole time-signature templates for omr-match.

usage: python timesig_templates.py OUT_DIR

A generic set of common signatures (not only the ones in our scores), engraved
by LilyPond at the scores' staff size and resolution with no staff lines, then
trimmed to the ink. Files are named time-N-D.png, plus time-C.png for common time
and time-C-cut.png for cut time.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

STAFF_SIZE = 22  # same as every score in scores.py
SIGS = ["2/4", "3/4", "4/4", "5/4", "2/2", "3/8", "5/8", "6/8", "7/8", "9/8", "12/8"]


def render(ly: str, out: Path) -> None:
    with tempfile.TemporaryDirectory() as d:
        src = Path(d) / "t.ly"
        src.write_text(ly)
        subprocess.run(["lilypond", "-dcrop", "-dresolution=300", "--png", "-o", str(Path(d) / "t"), str(src)],
                       check=True, capture_output=True)
        img = np.asarray(Image.open(Path(d) / "t.cropped.png").convert("L"))
    ink = np.argwhere(img < 128)
    (y0, x0), (y1, x1) = ink.min(0), ink.max(0)
    Image.fromarray(img[max(0, y0 - 2): y1 + 3, max(0, x0 - 2): x1 + 3]).save(out)


def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    head = (f'\\version "2.24.0"\n#(set-global-staff-size {STAFF_SIZE})\n'
            '\\paper { indent = 0 }\n\\layout { \\context { \\Staff '
            '\\remove "Staff_symbol_engraver" \\remove "Clef_engraver" \\remove "Bar_engraver" } }\n')
    names = []
    for sig in SIGS:
        n, dd = sig.split("/")
        body = f'{{ \\numericTimeSignature \\time {sig} s{dd}*{n} }}'
        render(head + body, out / f"time-{n}-{dd}.png")
        names.append(f"time-{n}-{dd}")
    render(head + "{ \\defaultTimeSignature \\time 4/4 s1 }", out / "time-C.png")
    render(head + "{ \\defaultTimeSignature \\time 2/2 s1 }", out / "time-C-cut.png")
    names += ["time-C", "time-C-cut"]
    print("time-signature templates:", ", ".join(names))


if __name__ == "__main__":
    main()
