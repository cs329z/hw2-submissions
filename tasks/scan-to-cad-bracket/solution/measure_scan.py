"""Oracle measurement: recover every bracket parameter from the noisy, posed scan.

    python3 measure_scan.py /app/scan/bracket.stl /app/params.json

Uses only numpy and the design rules in instruction.md (no hidden information):
  1. Pose: the axis whose planar faces cover the most area is Z (plate top),
     the next perpendicular one is Y (flange faces). The base was not scanned,
     so the larger Z-facing side is the top (+Z); the flange (the tallest
     material) sits at +Y. z = 0 comes from the open bottom rim of the mesh.
  2. Axis-aligned planes give the plate, flange and rib dimensions.
  3. Curved walls are clustered and circle-fitted to get the holes,
     counterbores, corners, slot ends, bearing bore and flange bolt holes; the
     chamfer cones give bore_chamfer.
  4. The sloped rib faces give rib_length and rib_height from their edge vertices.
Values are rounded to 0.1 mm, as the designer's dimensions are.
"""

from __future__ import annotations

import json
import sys

import numpy as np

AXIS_DOT = 0.999  # |n . axis| above this: face is perpendicular to the axis
WALL_DOT = 0.2  # |n . axis| below this: face is (roughly) parallel to the axis


def load_stl(path: str) -> np.ndarray:
    data = np.fromfile(path, dtype=np.uint8)
    count = int(np.frombuffer(data[80:84].tobytes(), dtype="<u4")[0])
    record = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("attr", "<u2")])
    return np.frombuffer(data[84 : 84 + count * 50].tobytes(), dtype=record)["v"].astype(float)


def normals_and_areas(tris: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    cross = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    norm = np.linalg.norm(cross, axis=1)
    return cross / norm[:, None], norm / 2


def dominant_axis(normals, areas, exclude=None):
    """Direction (unsigned) whose aligned triangles cover the most area."""
    order = np.argsort(-areas)[:400]
    best, best_area = None, -1.0
    for d in normals[order]:
        if exclude is not None and abs(d @ exclude) > WALL_DOT:
            continue
        aligned = np.abs(normals @ d) > AXIS_DOT
        total = areas[aligned].sum()
        if total > best_area:
            best, best_area = d, total
    # refine: area-weighted mean of aligned normals (sign-normalised)
    aligned = np.abs(normals @ best) > AXIS_DOT
    signed = normals[aligned] * np.sign(normals[aligned] @ best)[:, None]
    d = (signed * areas[aligned, None]).sum(0)
    return d / np.linalg.norm(d)


def pose(tris: np.ndarray) -> np.ndarray:
    normals, areas = normals_and_areas(tris)
    a1 = dominant_axis(normals, areas)
    a2 = dominant_axis(normals, areas, exclude=a1)
    a2 = a2 - (a2 @ a1) * a1
    a2 /= np.linalg.norm(a2)
    axes = [a1, a2, np.cross(a1, a2)]

    def sided(d):
        return areas[normals @ d > AXIS_DOT].sum(), areas[normals @ d < -AXIS_DOT].sum()

    # X: least planar area (only the narrow side faces and rib faces).
    x_idx = min(range(3), key=lambda i: sum(sided(axes[i])))
    rest = [axes[i] for i in range(3) if i != x_idx]
    # Z: the most one-sided direction (top scanned, base not); Y faces balance.
    imbalance = [abs(np.subtract(*sided(d))) / sum(sided(d)) for d in rest]
    z = rest[int(np.argmax(imbalance))]
    y = rest[int(np.argmin(imbalance))]
    up, down = sided(z)
    if down > up:
        z = -z
    pts = tris.reshape(-1, 3)
    heights = pts @ z
    tall = pts[heights > np.quantile(heights, 0.9)]  # flange material
    if (tall @ y).mean() < (pts @ y).mean():
        y = -y
    x = np.cross(y, z)
    return np.vstack([x, y, z])


def plane_levels(tris, normals, areas, axis: int, gap: float = 0.3):
    """Area-weighted levels of the planes perpendicular to one frame axis."""
    sel = np.abs(normals[:, axis]) > AXIS_DOT
    coords = tris[sel][:, :, axis].mean(1)
    w = areas[sel]
    order = np.argsort(coords)
    coords, w = coords[order], w[order]
    levels, start = [], 0
    for i in range(1, len(coords) + 1):
        if i == len(coords) or coords[i] - coords[i - 1] > gap:
            seg = slice(start, i)
            levels.append((np.average(coords[seg], weights=w[seg]), w[seg].sum()))
            start = i
    return levels


def cluster_xy(points: np.ndarray, link: float) -> list[np.ndarray]:
    """Single-linkage clusters of 2D points (pairs closer than `link` join)."""
    parent = np.arange(len(points))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(points)):
        close = np.flatnonzero(np.hypot(*(points[i + 1 :] - points[i]).T) < link) + i + 1
        for j in close:
            a, b = find(i), find(j)
            if a != b:
                parent[a] = b
    roots = np.array([find(i) for i in range(len(points))])
    return [np.flatnonzero(roots == r) for r in np.unique(roots)]


def fit_circle(xy: np.ndarray) -> tuple[float, float, float]:
    a = np.column_stack([2 * xy[:, 0], 2 * xy[:, 1], np.ones(len(xy))])
    b = (xy**2).sum(1)
    cx, cy, c = np.linalg.lstsq(a, b, rcond=None)[0]
    return cx, cy, float(np.sqrt(c + cx * cx + cy * cy))


def measure(path: str) -> dict:
    raw = load_stl(path)
    rot = pose(raw)
    tris = raw @ rot.T
    normals, areas = normals_and_areas(tris)

    xs, ys = (plane_levels(tris, normals, areas, a) for a in range(2))
    # z = 0: the bottom face is missing, but the open rim of the mesh (bottom
    # edges of the plate sides, holes and slot) lies on it.
    heights = tris[:, :, 2].reshape(-1)
    z0 = heights[heights < heights.min() + 0.25].mean()
    origin = np.array([xs[0][0], ys[0][0], z0])
    tris = tris - origin
    xs, ys, zs = (plane_levels(tris, normals, areas, a) for a in range(3))

    L, W, H = xs[-1][0], ys[-1][0], zs[-1][0]
    T = max(zs[:-1], key=lambda lv: lv[1])[0]  # plate top: biggest Z plane below the flange top
    floor = [lv for lv in zs if 0.2 < lv[0] < T - 0.05][0][0]  # counterbore floors
    Ft = W - max(ys[1:-1], key=lambda lv: lv[1])[0]  # flange front face
    # Interior X planes with real area are the rib side faces (each ~0.5 * rib
    # triangle); tiny "levels" come from cylinder facets that happen to face X.
    rib_x = [lv[0] for lv in xs[1:-1] if lv[1] > 50]
    rib_inset, rib_thickness = rib_x[0], rib_x[1] - rib_x[0]

    # Sloped rib face: n has Y and Z components only.
    y_front = W - Ft
    slope = (np.abs(normals[:, 0]) < 0.05) & (np.abs(normals[:, 1]) > 0.5) & (np.abs(normals[:, 2]) > 0.5)
    slope &= tris[:, :, 1].mean(1) < y_front - 0.3  # exclude the bore chamfer cones (inside the flange)
    slope &= areas > 20.0  # the rib slopes are a few large triangles; noise tilts small ones
    # The slope's vertices sit on its top edge (at the rib peak, on the flange
    # face) or its bottom edge (at the rib toe, on the plate top); averaging each
    # edge's vertices is more robust to noise than extrapolating a plane fit.
    pts = tris[slope].reshape(-1, 3)
    mid = pts[:, 2].mean()
    rib_height = pts[pts[:, 2] > mid, 2].mean() - T
    rib_length = y_front - pts[pts[:, 2] <= mid, 1].mean()

    # Vertical curved walls (normals perpendicular to Z, not along X or Y).
    vertical = (np.abs(normals[:, 2]) < WALL_DOT) & (np.abs(normals[:, 0]) < AXIS_DOT) & (np.abs(normals[:, 1]) < AXIS_DOT)
    # Every vertical cylindrical feature lies inside the plate (z <= T), which
    # drops noisy triangles from flat walls of the flange, ribs and bore. The
    # features are >= 2.2 mm apart in XY (hole vs. counterbore wall), so
    # single-linkage clustering of triangle centroids (1.2 mm) separates them.
    inside = vertical & (tris[:, :, 2].max(1) < T + 0.2)
    clusters = [c for c in cluster_xy(tris[inside][:, :, :2].mean(1), 1.2) if len(c) >= 20]
    wall_tris = tris[inside]

    holes, cbores, corners, slot_ends = [], [], [], []
    for members in clusters:
        p = wall_tris[members].reshape(-1, 3)
        cx, cy, r = fit_circle(p[:, :2])
        zlo, zhi = np.percentile(p[:, 2], [2, 98])  # robust to a stray vertex
        if zlo > floor - 0.2:
            cbores.append((cx, cy, r))
        elif zhi < floor + 0.2:
            holes.append((cx, cy, r))
        elif cy < W / 4 and (cx < L / 4 or cx > 3 * L / 4):
            corners.append((cx, cy, r))
        else:
            slot_ends.append((cx, cy, r))

    # Bearing bore: curved wall whose normals are perpendicular to Y.
    bore_sel = (np.abs(normals[:, 1]) < WALL_DOT) & (np.abs(normals[:, 0]) < AXIS_DOT) & (np.abs(normals[:, 2]) < AXIS_DOT)
    in_flange = (tris[:, :, 1].min(1) > W - Ft - 0.2) & (tris[:, :, 2].min(1) > T + 0.2)
    flange_tris = tris[bore_sel & in_flange]
    fits = []
    for members in cluster_xy(flange_tris[:, :, [0, 2]].mean(1), 1.2):
        if len(members) >= 20:
            fits.append(fit_circle(flange_tris[members].reshape(-1, 3)[:, [0, 2]]))
    fits.sort(key=lambda f: -f[2])
    (bore_x, bore_z, bore_r), bolts = fits[0], fits[1:]
    bolt_circle = 2 * np.mean([np.hypot(bx - bore_x, bz - bore_z) for bx, bz, _ in bolts])

    # Chamfer cones: normals at ~45 degrees to Y, inside the flange near the bore.
    # On a 45-degree cone, (distance from axis) + (depth below the face) = r + c.
    cone = (np.abs(np.abs(normals[:, 1]) - 0.707) < 0.15) & in_flange
    cpts = tris[cone].reshape(-1, 3)
    rho = np.hypot(cpts[:, 0] - bore_x, cpts[:, 2] - bore_z)
    near = rho < bore_r + 4
    depth = np.minimum(cpts[:, 1] - y_front, W - cpts[:, 1])
    bore_chamfer = np.mean(rho[near] + depth[near]) - bore_r

    insets = []
    for cx, cy, _ in holes:
        insets.append(min(cx, L - cx))
        insets.append(cy if cy < y_front / 2 else y_front - cy)
    slot_r = np.mean([r for *_, r in slot_ends])
    slot_span = abs(slot_ends[0][0] - slot_ends[1][0])

    params = {
        "plate_length": L,
        "plate_width": W,
        "plate_thickness": T,
        "corner_radius": np.mean([r for *_, r in corners]),
        "hole_diameter": 2 * np.mean([r for *_, r in holes]),
        "cbore_diameter": 2 * np.mean([r for *_, r in cbores]),
        "cbore_depth": T - floor,
        "hole_inset": np.mean(insets),
        "slot_length": slot_span + 2 * slot_r,
        "slot_width": 2 * slot_r,
        "flange_height": H,
        "flange_thickness": Ft,
        "bore_diameter": 2 * bore_r,
        "bore_height": bore_z,
        "bore_chamfer": bore_chamfer,
        "bolt_circle_diameter": bolt_circle,
        "flange_hole_diameter": 2 * np.mean([r for *_, r in bolts]),
        "rib_thickness": rib_thickness,
        "rib_inset": rib_inset,
        "rib_length": rib_length,
        "rib_height": rib_height,
    }
    counts = dict(holes=len(holes), cbores=len(cbores), corners=len(corners), slot_ends=len(slot_ends), bolts=len(bolts))
    if counts != dict(holes=4, cbores=4, corners=2, slot_ends=2, bolts=4):
        raise RuntimeError(f"unexpected feature counts: {counts}")
    return {k: round(float(v), 1) for k, v in params.items()}, {k: float(v) for k, v in params.items()}


if __name__ == "__main__":
    rounded, unrounded = measure(sys.argv[1])
    for k in rounded:
        print(f"{k:18s} {unrounded[k]:9.4f} -> {rounded[k]}")
    with open(sys.argv[2], "w") as fh:
        json.dump(rounded, fh, indent=2)
