"""Turn a clean LilyPond render into a deterministic scan of a page that was
not lying flat (e.g. the inside edge of a bound book lifting off the glass).

Pipeline, in physical order:
  1. paper (generous margin; the scan frame is cropped to the music later)
  1b. ink bleed: plate-printed ink spreads irregularly into the paper fibres,
     so stroke edges swell and feather by different amounts across the page
  2. page curl along one edge: staff lines bow toward the edge and the
     content is foreshortened as the paper rises away from the glass
  2b. skew: the curled page lies crooked on the glass (shadow rotates with it)
  2c. scan frame cropped to the music + margin, entirely inside the page
  3. downsample to scanner resolution, optical blur
  4. colour: ink composited onto yellowed paper; shadow falling into the
     curl (computed in page coordinates in step 2) + gentle lamp gradient
  5. sensor noise (luminance + a little chroma)
  6. scanner post-processing: auto-levels with gamma (paper -> white,
     ink -> black), unsharp mask, quantization to a few grey levels
  7. JPEG round-trip

usage: python degrade.py clean.png out.png [options]   (see --help)
"""

from __future__ import annotations

import argparse
import io

import numpy as np
from PIL import Image, ImageFilter


def bilinear(src: np.ndarray, sx: np.ndarray, sy: np.ndarray, fill: float) -> np.ndarray:
    h, w = src.shape
    x0 = np.floor(sx).astype(int)
    y0 = np.floor(sy).astype(int)
    fx, fy = sx - x0, sy - y0
    padded = np.pad(src, 1, constant_values=fill)

    def at(yi, xi):
        return padded[np.clip(yi + 1, 0, h + 1), np.clip(xi + 1, 0, w + 1)]

    out = (
        at(y0, x0) * (1 - fx) * (1 - fy)
        + at(y0, x0 + 1) * fx * (1 - fy)
        + at(y0 + 1, x0) * (1 - fx) * fy
        + at(y0 + 1, x0 + 1) * fx * fy
    )
    outside = (sx < -1) | (sx > w) | (sy < -1) | (sy > h)
    out[outside] = fill
    return out


def map_symbols(path_in, path_out, *, pad, k, lift, sign, h, w, clean_h, bow, fan, angle, box, size):
    """Forward-map clean-render coordinates through the same page curl, skew,
    crop and scale that the image went through (the image pipeline itself uses
    inverse maps, so this inverts them point by point)."""
    import json
    import math

    grid = np.arange(-w, 2 * w, 0.25, dtype=np.float64)
    fwd = grid + sign * k * lift(grid) ** 2          # source x as a function of output x (monotone)
    cx, cy = w / 2, h / 2
    th = math.radians(angle)
    sx_scale, sy_scale = size[0] / (box[2] - box[0]), size[1] / (box[3] - box[1])

    def pt(u, v):
        px, py = u + pad, v + pad
        xo = float(np.interp(px, fwd, grid))
        s2 = float(lift(np.array([xo]))[0] ** 2)
        yo = (py - bow * clean_h * s2 - fan * s2 * h / 2) / (1 - fan * s2)
        xr = cx + (xo - cx) * math.cos(th) + (yo - cy) * math.sin(th)
        yr = cy - (xo - cx) * math.sin(th) + (yo - cy) * math.cos(th)
        return ((xr - box[0]) * sx_scale, (yr - box[1]) * sy_scale)

    def bbox(b):
        corners = [pt(b[0], b[1]), pt(b[2], b[1]), pt(b[0], b[3]), pt(b[2], b[3])]
        xs, ys = [c[0] for c in corners], [c[1] for c in corners]
        return [round(min(xs), 1), round(min(ys), 1), round(max(xs), 1), round(max(ys), 1)]

    with open(path_in) as f:
        d = json.load(f)
    for sym in d["symbols"]:
        pts = sym.pop("outline", None)
        if pts:
            mapped = [pt(u, v) for u, v in pts]
            xs, ys = [q[0] for q in mapped], [q[1] for q in mapped]
            sym["box"] = [round(min(xs), 1), round(min(ys), 1), round(max(xs), 1), round(max(ys), 1)]
        else:
            sym["box"] = bbox(sym["box"])
    for st in d["staves"]:
        lines = [[] for _ in range(5)]
        for x, ys in st["samples"]:
            for li, y in enumerate(ys):
                lines[li].append([round(c, 1) for c in pt(x, y)])
        st["lines"] = lines  # L1 (bottom) .. L5, each a polyline in scan coords
        del st["samples"]
        st["box"] = bbox(st["box"])
    d["size"] = list(size)
    d["spacing"] = round(d["spacing"] * sy_scale * math.cos(th), 2)
    with open(path_out, "w") as f:
        json.dump(d, f)


def lowfreq_field(h: int, w: int, grain: float, rng: np.random.Generator) -> np.ndarray:
    """Smooth random field in [0, 1] with features about `grain` pixels across."""
    gh, gw = max(2, int(h / grain) + 2), max(2, int(w / grain) + 2)
    coarse = Image.fromarray((rng.random((gh, gw)) * 255).astype(np.uint8))
    return np.asarray(coarse.resize((w, h), Image.BICUBIC), dtype=np.float32) / 255.0


def ink_bleed(page: Image.Image, strength: float, radius: float, grain: float,
              rng: np.random.Generator) -> Image.Image:
    """Irregular ink spread: a blurred halo of the ink, gated by a patchy field
    so some strokes swell and feather while others stay crisp, plus fine
    fibre-scale wicking along the edges."""
    ink = 1.0 - np.asarray(page, dtype=np.float32) / 255.0
    h, w = ink.shape
    halo = np.asarray(
        Image.fromarray((ink * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius)),
        dtype=np.float32) / 255.0
    patch = lowfreq_field(h, w, grain, rng) ** 1.5           # where the plate over-inked
    fibre = lowfreq_field(h, w, max(radius * 1.5, 2.0), rng)  # paper-fibre wicking
    spread = strength * halo * (0.35 + 1.3 * patch) * (0.6 + 0.8 * fibre)
    # bled ink is darkest next to the stroke and fades outward
    out = np.maximum(ink, np.clip(spread * 1.6, 0, 1) ** 1.3)
    return Image.fromarray(((1.0 - np.clip(out, 0, 1)) * 255).astype(np.uint8))


def curl_profile(xo: np.ndarray, w: int, frac: float, edge: str) -> np.ndarray:
    """0 on the flat part of the page, rising smoothly to 1 at the curled edge."""
    x0 = frac * w
    d = xo if edge == "left" else (w - 1 - xo)
    return np.clip((x0 - d) / x0, 0.0, 1.0)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--seed", type=int, default=329)
    ap.add_argument("--paper", default="250,245,224", help="paper colour R,G,B (light yellow)")
    ap.add_argument("--ink", default="28,26,30", help="ink colour R,G,B")
    ap.add_argument("--bleed", type=float, default=0.8, help="ink bleed strength (0 = off)")
    ap.add_argument("--bleed-radius", type=float, default=2.7, help="bleed spread, source pixels (300 dpi)")
    ap.add_argument("--bleed-grain", type=float, default=40.0, help="size of bleed patches, source pixels")
    ap.add_argument("--margin", type=float, default=0.015, help="paper margin, fraction of width")
    ap.add_argument("--angle", type=float, default=3.0, help="skew on the glass, degrees")
    ap.add_argument("--edge", choices=["left", "right"], default="left", help="curled edge")
    ap.add_argument("--curl-width", type=float, default=0.60, help="fraction of page width that is lifted")
    ap.add_argument("--curl-bow", type=float, default=0.085, help="vertical bow at the edge, fraction of height")
    ap.add_argument("--curl-fan", type=float, default=0.06, help="extra vertical stretch at the edge")
    ap.add_argument("--curl-squeeze", type=float, default=0.36, help="horizontal foreshortening at the edge")
    ap.add_argument("--scale", type=float, default=0.44)
    ap.add_argument("--blur", type=float, default=0.9)
    ap.add_argument("--shadow", type=float, default=0.55, help="darkening where the page lifts off the glass (0-1)")
    ap.add_argument("--lamp", type=float, default=0.10, help="lamp gradient across the page (0-1)")
    ap.add_argument("--noise", type=float, default=20.0, help="sensor noise sigma, 0-255 units")
    ap.add_argument("--black", type=float, default=3.0, help="auto-levels black-point percentile")
    ap.add_argument("--white", type=float, default=85.0, help="auto-levels white-point percentile")
    ap.add_argument("--gamma", type=float, default=1.3, help=">1 darkens midtones (thicker strokes)")
    ap.add_argument("--sharpen", type=float, default=120.0, help="unsharp-mask percent (0 = off)")
    ap.add_argument("--levels", type=int, default=8, help="grey levels after quantization (0 = off)")
    ap.add_argument("--jpeg", type=int, default=70, help="JPEG quality round-trip (0 = off)")
    ap.add_argument("--jitter-seed", type=int,
                    help="draw skew/curl/shadow/bleed/noise/JPEG settings at random around the defaults "
                         "(seeded); the drawn values are printed as JSON on stdout")
    ap.add_argument("--map-in", help="symbols JSON in clean-render coords (detections.py) to map into scan coords")
    ap.add_argument("--map-out", help="where to write the mapped symbols JSON")
    a = ap.parse_args()
    if a.jitter_seed is not None:
        jr = np.random.default_rng(a.jitter_seed)
        u = lambda lo, hi: float(jr.uniform(lo, hi))  # noqa: E731
        a.angle = u(1.5, 4.0) * (1 if jr.random() < 0.5 else -1)
        a.curl_width = u(0.50, 0.70)
        a.curl_bow *= u(0.8, 1.2)
        a.curl_fan *= u(0.8, 1.2)
        a.curl_squeeze *= u(0.8, 1.2)
        a.shadow = u(0.45, 0.62)
        a.bleed *= u(0.8, 1.2)
        a.noise *= u(0.75, 1.25)
        a.jpeg = int(round(u(60, 80)))
        import json as _json
        print(_json.dumps({"jitter_seed": a.jitter_seed, **{k: round(getattr(a, k), 4) for k in (
            "angle", "curl_width", "curl_bow", "curl_fan", "curl_squeeze", "shadow", "bleed", "noise", "jpeg")}}))
    rng = np.random.default_rng(a.seed)

    # 1. the page: generous paper around the music, so the page boundary never
    #    reaches the scan frame after curl + skew (the frame is cropped in 2c)
    img = Image.open(a.src).convert("L")  # ink map; colour is applied in step 4
    pad = int(0.15 * max(img.size))
    page = Image.new("L", (img.width + 2 * pad, img.height + 2 * pad), 255)
    page.paste(img, (pad, pad))
    if a.bleed:
        page = ink_bleed(page, a.bleed, a.bleed_radius, a.bleed_grain, rng)
    src = np.asarray(page, dtype=np.float32)
    h, w = src.shape
    m = int(a.margin * img.width)  # visible border kept around the music

    # 2. page curl, in page coordinates. The lift is anchored at the music's
    #    edge (where the scan frame will be) and keeps rising beyond it, so the
    #    curl and its shadow run continuously out of the frame.
    #    Inverse map: for every output pixel, where on the flat page it came from.
    clean_h = img.height
    ink_l, ink_r = pad, pad + img.width
    span = ink_r - ink_l + 2 * m
    x0 = a.curl_width * span
    yo, xo = np.mgrid[0:h, 0:w].astype(np.float32)

    # The squeeze pushes the music away from the edge, so anchor the lift at
    # where the frame edge lands AFTER warping: the music's edge (source ink_l)
    # must appear m pixels inside it, i.e. frame + m - k*s(frame + m)^2 = ink_l.
    k = a.curl_squeeze * x0
    s_e = min(max((x0 - m) / x0, 0.0), 1.6)
    frame = (ink_l - m + k * s_e**2) if a.edge == "left" else (ink_r + m - k * s_e**2)

    def lift(x):
        d = (x - frame) if a.edge == "left" else (frame - x)
        return np.clip((x0 - d) / x0, 0.0, 1.6)

    s2 = lift(xo) ** 2
    sign = -1.0 if a.edge == "left" else 1.0
    # foreshortening: d(src_x)/d(x_out) = 1 + 2*squeeze*s > 1 toward the edge
    sx = xo + sign * k * s2
    yc = (yo - h / 2) / (img.height / 2)
    sy = yo + a.curl_bow * img.height * s2 - a.curl_fan * (img.height / 2) * s2 * yc
    warped = bilinear(src, sx, sy, fill=255.0)
    # shadow of the lifted paper, also in page coordinates (1 = fully lit)
    # the raised paper keeps falling away from the lamp, so the shadow keeps
    # deepening toward (and past) the frame edge instead of levelling off
    shade = np.clip(1.0 - a.shadow * (np.clip(lift(xo), 0, 1.6) / 1.15) ** 1.4, 0.18, 1.0)

    # 2b. skew: the curled page lies crooked on the glass; the shadow turns with it
    img = Image.fromarray(np.clip(warped, 0, 255).astype(np.uint8)).rotate(
        a.angle, resample=Image.BICUBIC, fillcolor=255)
    shade_img = Image.fromarray((shade * 255).astype(np.uint8)).rotate(
        a.angle, resample=Image.BILINEAR, fillcolor=int((1.0 - a.shadow) * 255))

    # 2c. scan frame: the music's bounding box plus the margin, all inside the page
    ink = np.asarray(img) < 128
    rows, cols = np.where(ink.any(axis=1))[0], np.where(ink.any(axis=0))[0]
    box = (max(cols[0] - m, 0), max(rows[0] - m, 0), cols[-1] + m + 1, rows[-1] + m + 1)
    img, shade_img = img.crop(box), shade_img.crop(box)

    # 3. scanner resolution + optics
    size = (int(img.width * a.scale), int(img.height * a.scale))
    if a.map_in:
        map_symbols(a.map_in, a.map_out, pad=pad, k=k, lift=lift, sign=sign, h=h, w=w,
                    clean_h=clean_h, bow=a.curl_bow, fan=a.curl_fan, angle=a.angle,
                    box=box, size=size)
    img = img.resize(size, Image.LANCZOS).filter(ImageFilter.GaussianBlur(a.blur))
    shade = np.asarray(shade_img.resize(size, Image.BILINEAR), dtype=np.float32) / 255.0
    arr = np.asarray(img, dtype=np.float32)
    h, w = arr.shape

    # 4. colour + illumination: shadow deepens into the curl
    paper = np.array([float(v) for v in a.paper.split(",")], dtype=np.float32)
    inkc = np.array([float(v) for v in a.ink.split(",")], dtype=np.float32)
    ink = (1.0 - arr / 255.0)[..., None]
    rgb = paper * (1.0 - ink) + inkc * ink
    yo, xo = np.mgrid[0:h, 0:w].astype(np.float32)
    light = shade * (1.0 - a.lamp * (yo / h) * 0.5 - a.lamp * (1 - xo / w) * 0.5)
    rgb = rgb * 0.95 * light[..., None]  # scanner lamp never quite reaches full white

    # 5. sensor noise: mostly luminance, a little per-channel chroma
    rgb += rng.normal(0, a.noise, (h, w, 1)) + rng.normal(0, a.noise * 0.35, (h, w, 3))

    # 6. scanner post-processing; one black/white point from luminance so the
    #    paper's yellow cast survives auto-levels, as it does on real scans
    lum = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    lo, hi = np.percentile(lum, [a.black, a.white])
    rgb = np.clip((rgb - lo) / max(hi - lo, 1e-6), 0, 1) ** a.gamma * 255
    img = Image.fromarray(rgb.astype(np.uint8), "RGB")
    if a.sharpen:
        img = img.filter(ImageFilter.UnsharpMask(radius=1.5, percent=int(a.sharpen), threshold=2))
    arr = np.asarray(img, dtype=np.float32)
    if a.levels:
        step = 255.0 / (a.levels - 1)
        arr = np.round(arr / step) * step
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

    # 7. JPEG
    if a.jpeg:
        buf = io.BytesIO()
        out.save(buf, format="JPEG", quality=a.jpeg)
        out = Image.open(io.BytesIO(buf.getvalue())).convert("RGB")
    out.save(a.dst)


if __name__ == "__main__":
    main()
