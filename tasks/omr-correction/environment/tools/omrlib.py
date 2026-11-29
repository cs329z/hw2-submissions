"""Shared helpers for the omr-* proofreading tools (image loading, staff geometry).

These tools deliberately do NOT recognise symbols (noteheads, accidentals,
rests, flags, barlines, clefs, text). They only render pixels and measure
staff-line geometry.
"""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter


def load_gray(path: str, flatten: bool = True, denoise: bool = True) -> np.ndarray:
    """Greyscale image, cleaned the way omr-view shows it: by default with
    uneven lighting (shadows, lamp falloff) divided out so one threshold works
    across the whole page, and with the scan grain smoothed away (a light
    Gaussian blur, sigma 1.2 px) so thresholding does not turn grain into
    ink. flatten=False returns the raw pixels; denoise=False keeps the grain.
    Accepts a score folder (uses its score.png)."""
    import os
    if os.path.isdir(path):  # a score folder: use its scan
        path = os.path.join(path, "score.png")
    im = Image.open(path).convert("L")
    gray = np.asarray(im, dtype=np.float32)
    if not flatten:
        return gray
    bg = im.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(20))
    bg = np.maximum(np.asarray(bg, dtype=np.float32), 1.0)
    out = np.clip(gray / bg * 240.0, 0, 255)
    if denoise:
        import cv2
        out = cv2.GaussianBlur(out, (0, 0), 1.2)
    return out


def otsu(values: np.ndarray) -> float:
    hist, edges = np.histogram(values, bins=256, range=(0, 256))
    p = hist.astype(np.float64) / max(hist.sum(), 1)
    omega = np.cumsum(p)
    mu = np.cumsum(p * np.arange(256))
    mu_t = mu[-1]
    with np.errstate(divide="ignore", invalid="ignore"):
        sigma_b = (mu_t * omega - mu) ** 2 / (omega * (1 - omega))
    return float(np.nanargmax(sigma_b))


def ink_mask(gray: np.ndarray, threshold: float | None = None) -> np.ndarray:
    t = otsu(gray) if threshold is None else threshold
    return gray < t


# ------------------------------------------------------------------ staves
def _line_mask(gray: np.ndarray) -> np.ndarray:
    """Binary mask of long, thin horizontal strokes (staff lines, plus some
    beams/slurs), robust to grain and uneven lighting."""
    import cv2

    g = cv2.medianBlur(np.clip(gray, 0, 255).astype(np.uint8), 3)
    block = max(31, (min(g.shape) // 12) | 1)
    ink = cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, block, 15)
    length = max(25, g.shape[1] // 45)
    return cv2.morphologyEx(ink, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (length, 1))) > 0


def _line_rows(profile: np.ndarray, min_frac: float, max_thick: float) -> list[float]:
    """Centres of thin horizontal runs where most of the strip is ink."""
    rows, out, start = profile >= min_frac, [], None
    for y, on in enumerate(list(rows) + [False]):
        if on and start is None:
            start = y
        elif not on and start is not None:
            if y - start <= max_thick:
                out.append((start + y - 1) / 2)
            start = None
    return out


def _candidates(centres: list[float], spacing: float, tol: float = 0.25) -> list[tuple]:
    """Every run of 5 consecutive line centres spaced roughly like a staff."""
    cands = []
    for i in range(len(centres) - 4):
        win = centres[i:i + 5]
        gaps = np.diff(win)
        if np.all(np.abs(gaps - spacing) <= tol * spacing):
            cands.append((float(np.std(gaps)), i, win))
    return cands


def _staves_in_strip(centres: list[float], spacing: float, tol: float = 0.15) -> list[list[float]]:
    """Non-overlapping staves in one strip, most regular first (so a slur or
    beam lying just outside the staff cannot displace a real line)."""
    cands = _candidates(centres, spacing, tol)
    chosen, used = [], set()
    for _, i, win in sorted(cands):
        if used.isdisjoint(range(i, i + 5)):
            chosen.append(win)
            used.update(range(i, i + 5))
    return sorted(chosen, key=lambda w: w[0])


def _smooth_line(xs: np.ndarray, ys: np.ndarray, spacing: float, win: int = 7) -> np.ndarray:
    """Local robust smoothing of one staff line's samples: drop points far from
    their running median (beams/slurs grabbed by mistake), then take a running
    median. Local, so it follows a curl that is flat in one part of the page
    and bends sharply near an edge."""
    n = len(ys)
    med = np.array([np.median(ys[max(0, i - win // 2): i + win // 2 + 1]) for i in range(n)])
    keep = np.abs(ys - med) <= max(0.25 * spacing, 1.5)
    xk, yk = xs[keep], ys[keep]
    if len(xk) < 2:
        xk, yk = xs, ys
    sm = np.array([np.median(yk[max(0, i - win // 2): i + win // 2 + 1]) for i in range(len(yk))])
    return np.interp(xs, xk, sm)


def detect_staves(gray: np.ndarray, step: int = 12, strip: int = 32) -> list[dict]:
    """Staff-line geometry per system.

    Returns systems top to bottom; each is a dict with
      samples   [(x, [y_L1 .. y_L5]), ...] measured positions (L1 = bottom line)
      xs, ys    the same, smoothed, as arrays (ys[:, k] = line L(k+1))
      x_min, x_max  measured range; outside it positions are extrapolated
      spacing   staff-space height in px
    """
    mask = _line_mask(gray)
    h, w = mask.shape
    xs = list(range(strip // 2, w - strip // 2, step))
    profiles = [mask[:, x - strip // 2: x + strip // 2].mean(axis=1) for x in xs]

    # page-wide staff spacing: most common gap between neighbouring line centres
    gaps = []
    for prof in profiles:
        c = _line_rows(prof, 0.5, 8)
        gaps.extend(np.diff(c))
    gaps = np.array([g for g in gaps if 5 <= g <= 80])
    if gaps.size == 0:
        return []
    hist, edges = np.histogram(gaps, bins=np.arange(5, 81, 0.5))
    spacing = float(edges[np.argmax(hist)] + 0.25)
    max_thick = max(3.0, 0.35 * spacing)

    rows_x = [_line_rows(prof, 0.35, max_thick) for prof in profiles]
    per_x = [_staves_in_strip(r, spacing) for r in rows_x]        # strict: for seeding
    best = max(range(len(xs)), key=lambda i: (len(per_x[i]), -abs(i - len(xs) / 2)))
    tracks = [{xs[best]: st} for st in per_x[best]]

    def match(prev: list[float], rows: list[float]) -> list[float] | None:
        """Continue a staff into the next strip line by line. Each of the 5
        lines takes the nearest detected line within 0.3 space; lines hidden
        by notes/lyrics are inferred from the shift the matched lines agree on.
        Needs >= 3 matched lines with consistent shifts."""
        if not rows:
            return None
        r = np.array(rows)
        shifts = {}
        for li, y in enumerate(prev):
            d = r - y
            j = int(np.argmin(np.abs(d)))
            if abs(d[j]) <= 0.3 * spacing:
                shifts[li] = float(d[j])
        if len(shifts) < 3:
            return None
        med = float(np.median(list(shifts.values())))
        shifts = {li: v for li, v in shifts.items() if abs(v - med) <= 0.2 * spacing}
        if len(shifts) < 3:
            return None
        return [y + shifts.get(li, med) for li, y in enumerate(prev)]

    def track(order):
        last = {k: per_x[best][k] for k in range(len(tracks))}
        for i in order:
            for k, prev in last.items():
                c = match(prev, rows_x[i])
                if c is not None:
                    tracks[k][xs[i]] = c
                    last[k] = c

    track(range(best + 1, len(xs)))
    track(range(best - 1, -1, -1))

    systems = []
    for t in tracks:
        if len(t) < 0.15 * len(xs):  # spurious: seen in too few strips
            continue
        samples = sorted((x, sorted(ys, reverse=True)) for x, ys in t.items())
        sx = np.array([x for x, _ in samples], float)
        sy = np.array([ys for _, ys in samples], float)
        smooth = np.stack([_smooth_line(sx, sy[:, k], spacing) for k in range(5)], axis=1)
        samples = [(int(x), list(map(float, row))) for x, row in zip(sx, smooth)]
        systems.append({"samples": samples, "xs": sx, "ys": smooth, "x_min": int(sx.min()),
                        "x_max": int(sx.max()), "spacing": spacing})
    systems.sort(key=lambda s: np.mean(s["samples"][len(s["samples"]) // 2][1]))
    return systems


def lines_at(system: dict, x: float) -> list[float]:
    """y of L1..L5 at column x: interpolated between measured samples; outside
    the measured range, continued linearly along the slope of the end samples."""
    xs, ys = system["xs"], system["ys"]
    lo, hi = system["x_min"], system["x_max"]
    if lo <= x <= hi:
        return [float(np.interp(x, xs, ys[:, k])) for k in range(5)]
    end = slice(0, 8) if x < lo else slice(-8, None)
    out = []
    for k in range(5):
        slope, icpt = np.polyfit(xs[end], ys[end, k], 1) if len(xs) >= 2 else (0.0, ys[0, k])
        out.append(float(slope * x + icpt))
    return out


def extrapolated(system: dict, x: float) -> bool:
    return not system["x_min"] <= x <= system["x_max"]


def nearest_system(systems: list[dict], x: float, y: float) -> int:
    return min(range(len(systems)), key=lambda k: abs(np.mean(lines_at(systems[k], x)) - y))


LETTERS = "CDEFGAB"
BOTTOM_LINE = {"treble": ("E", 4), "bass": ("G", 2), "alto": ("F", 3), "tenor": ("D", 3)}


def staff_position_name(clef: str, steps_above_bottom: int) -> str:
    letter, octave = BOTTOM_LINE[clef]
    idx = LETTERS.index(letter) + octave * 7 + steps_above_bottom
    return f"{LETTERS[idx % 7]}{idx // 7}"
