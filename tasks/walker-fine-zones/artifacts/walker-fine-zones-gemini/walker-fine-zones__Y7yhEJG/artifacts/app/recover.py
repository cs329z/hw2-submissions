"""Recover walker goals, desires, and exponent from heading queries."""
import json
import math
from pathlib import Path
import numpy as np
import scipy.optimize
from walker import heading


def angle_diff(a, b):
    """Compute difference a - b in degrees, wrapped to (-180, 180]."""
    d = (a - b) % 360.0
    if d > 180.0:
        d -= 360.0
    return d


def circle_refine(cx, cy, radii=(0.001, 0.0004, 0.00015)):
    """Refine goal position using concentric circle heading intersections."""
    for r in radii:
        angles = np.linspace(0.0, 2.0 * np.pi, 8, endpoint=False)
        lines_a = []
        lines_b = []
        for a in angles:
            sx = np.clip(cx + r * math.cos(a), 0.001, 0.999)
            sy = np.clip(cy + r * math.sin(a), 0.001, 0.999)
            h = heading(sx, sy)
            rad = math.radians(h)
            lines_a.append([math.sin(rad), -math.cos(rad)])
            lines_b.append(math.sin(rad) * sx - math.cos(rad) * sy)
        sol, _, _, _ = np.linalg.lstsq(lines_a, lines_b, rcond=None)
        if math.hypot(sol[0] - cx, sol[1] - cy) < 2.5 * r:
            cx, cy = float(sol[0]), float(sol[1])
    return cx, cy


def refine_from_box(bx, by, half_box=0.025, m_fine=27):
    """Scan local fine grid, find cell with winding +1, and refine goal."""
    fxs = np.linspace(max(0.001, bx - half_box), min(0.999, bx + half_box), m_fine)
    fys = np.linspace(max(0.001, by - half_box), min(0.999, by + half_box), m_fine)
    fgrid = np.zeros((m_fine, m_fine))
    for i in range(m_fine):
        for j in range(m_fine):
            fgrid[i, j] = heading(fxs[i], fys[j])

    fine_cands = []
    for i in range(m_fine - 1):
        for j in range(m_fine - 1):
            h00 = fgrid[i, j]
            h10 = fgrid[i + 1, j]
            h11 = fgrid[i + 1, j + 1]
            h01 = fgrid[i, j + 1]
            w_turn = (
                angle_diff(h10, h00)
                + angle_diff(h11, h10)
                + angle_diff(h01, h11)
                + angle_diff(h00, h01)
            )
            if round(w_turn / 360.0) == 1:
                fine_cands.append(
                    (0.5 * (fxs[i] + fxs[i + 1]), 0.5 * (fys[j] + fys[j + 1]))
                )

    if not fine_cands:
        return None
    best_fc = min(fine_cands, key=lambda c: math.hypot(c[0] - bx, c[1] - by))
    return circle_refine(best_fc[0], best_fc[1])


def fit_p_and_w(goals_xy, grid_pts, grid_angles):
    """Fit distance exponent p and goal desires w using IRLS and 1D optimization."""
    k_curr = len(goals_xy)
    dists = np.min(
        [np.hypot(grid_pts[:, 0] - g[0], grid_pts[:, 1] - g[1]) for g in goals_xy],
        axis=0,
    )
    mask = dists >= 0.006
    sub_pts = grid_pts[mask]
    sub_ang = grid_angles[mask]
    if len(sub_pts) > 1500:
        step = len(sub_pts) // 1500
        sub_pts = sub_pts[::step][:1500]
        sub_ang = sub_ang[::step][:1500]

    rads = np.radians(sub_ang)
    sin_rads = np.sin(rads)
    cos_rads = np.cos(rads)

    dx = np.zeros((len(sub_pts), k_curr))
    dy = np.zeros((len(sub_pts), k_curr))
    d = np.zeros((len(sub_pts), k_curr))
    for k in range(k_curr):
        dx[:, k] = goals_xy[k][0] - sub_pts[:, 0]
        dy[:, k] = goals_xy[k][1] - sub_pts[:, 1]
        d[:, k] = np.hypot(dx[:, k], dy[:, k])

    def solve_w_for_p(p_cand):
        a_mat = np.zeros((len(sub_pts), k_curr))
        for k in range(k_curr):
            pull = 1.0 / (d[:, k] ** (p_cand + 1.0))
            a_mat[:, k] = pull * (dx[:, k] * sin_rads - dy[:, k] * cos_rads)
        _, _, vt = np.linalg.svd(a_mat)
        w = vt[-1]
        if np.sum(w) < 0:
            w = -w
        w = np.maximum(w, 0.0)
        max_w = np.max(w)
        if max_w == 0.0:
            return w, 1e9
        w /= max_w

        # Reweight by 1 / |F| (IRLS)
        for _ in range(2):
            px = np.zeros(len(sub_pts))
            py = np.zeros(len(sub_pts))
            for k in range(k_curr):
                pull = w[k] / (d[:, k] ** p_cand)
                px += pull * dx[:, k] / d[:, k]
                py += pull * dy[:, k] / d[:, k]
            f_norm = np.hypot(px, py)
            weights = 1.0 / np.maximum(f_norm, 1e-4)
            a_weighted = a_mat * weights[:, None]
            _, _, vt = np.linalg.svd(a_weighted)
            w = vt[-1]
            if np.sum(w) < 0:
                w = -w
            w = np.maximum(w, 0.0)
            max_w = np.max(w)
            if max_w == 0.0:
                return w, 1e9
            w /= max_w

        px = np.zeros(len(sub_pts))
        py = np.zeros(len(sub_pts))
        for k in range(k_curr):
            pull = w[k] / (d[:, k] ** p_cand)
            px += pull * dx[:, k] / d[:, k]
            py += pull * dy[:, k] / d[:, k]
        pred = np.degrees(np.arctan2(py, px))
        diff = (sub_ang - pred + 180.0) % 360.0 - 180.0
        loss = float(np.sum(diff ** 2))
        return w, loss

    def loss_p(p_cand):
        _, loss = solve_w_for_p(p_cand)
        return loss

    res = scipy.optimize.minimize_scalar(
        loss_p, bounds=(1.0, 3.0), method="bounded", options={"xatol": 1e-4}
    )
    best_p = float(res.x)
    best_w, _ = solve_w_for_p(best_p)
    return best_p, best_w


def main():
    # 1. Coarse Grid Survey (120x120 = 14,400 queries)
    n = 120
    xs = np.linspace(0.08, 0.92, n)
    ys = np.linspace(0.08, 0.92, n)
    grid_h = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            grid_h[i, j] = heading(xs[i], ys[j])

    # 2. Singularity detection via Total Variation and Winding
    cands = []
    for i in range(n - 1):
        for j in range(n - 1):
            h00 = grid_h[i, j]
            h10 = grid_h[i + 1, j]
            h11 = grid_h[i + 1, j + 1]
            h01 = grid_h[i, j + 1]
            dh1 = abs(angle_diff(h10, h00))
            dh2 = abs(angle_diff(h11, h10))
            dh3 = abs(angle_diff(h01, h11))
            dh4 = abs(angle_diff(h00, h01))
            tv = dh1 + dh2 + dh3 + dh4
            if tv > 200.0:
                cands.append(
                    np.array([0.5 * (xs[i] + xs[i + 1]), 0.5 * (ys[j] + ys[j + 1])])
                )

    # Cluster candidates (separation between true goals >= 0.1)
    clusters = []
    for c in cands:
        matched = False
        for cl in clusters:
            if np.hypot(c[0] - cl[0][0], c[1] - cl[0][1]) < 0.05:
                cl.append(c)
                matched = True
                break
        if not matched:
            clusters.append([c])

    # 3. Refine detected candidates using local fine grid and circle refinement
    refined_goals = []
    for cl in clusters:
        centroid = np.mean(cl, axis=0)
        res = refine_from_box(centroid[0], centroid[1], half_box=0.025, m_fine=27)
        if res:
            if all(
                math.hypot(res[0] - g[0], res[1] - g[1]) >= 0.05
                for g in refined_goals
            ):
                refined_goals.append(list(res))

    grid_pts = []
    grid_angles = []
    for i in range(n):
        for j in range(n):
            grid_pts.append((xs[i], ys[j]))
            grid_angles.append(grid_h[i, j])
    grid_pts = np.array(grid_pts)
    grid_angles = np.array(grid_angles)

    best_p, w = fit_p_and_w(refined_goals, grid_pts, grid_angles)

    # 4. Search for any missed goals using residuals
    while len(refined_goals) < 10:
        k_curr = len(refined_goals)
        dists = np.min(
            [
                np.hypot(grid_pts[:, 0] - g[0], grid_pts[:, 1] - g[1])
                for g in refined_goals
            ],
            axis=0,
        )
        mask = dists >= 0.05
        cand_pts = grid_pts[mask]
        cand_ang = grid_angles[mask]

        px = np.zeros(len(cand_pts))
        py = np.zeros(len(cand_pts))
        for k in range(k_curr):
            dx = refined_goals[k][0] - cand_pts[:, 0]
            dy = refined_goals[k][1] - cand_pts[:, 1]
            d = np.hypot(dx, dy)
            pull = w[k] / (d ** best_p)
            px += pull * dx / d
            py += pull * dy / d
        pred = np.degrees(np.arctan2(py, px))
        diff = np.abs((cand_ang - pred + 180.0) % 360.0 - 180.0)

        max_idx = int(np.argmax(diff))
        max_diff = float(diff[max_idx])

        if len(refined_goals) >= 3 and max_diff < 1.0:
            break

        bx, by = float(cand_pts[max_idx, 0]), float(cand_pts[max_idx, 1])
        res = refine_from_box(bx, by, half_box=0.035, m_fine=36)
        if res and all(
            math.hypot(res[0] - g[0], res[1] - g[1]) >= 0.05
            for g in refined_goals
        ):
            refined_goals.append(list(res))
            best_p, w = fit_p_and_w(refined_goals, grid_pts, grid_angles)
        else:
            break

    # Final fit of p and w
    best_p, w = fit_p_and_w(refined_goals, grid_pts, grid_angles)

    out = {
        "p": round(best_p, 5),
        "goals": [
            {
                "x": round(float(gx), 7),
                "y": round(float(gy), 7),
                "desire": round(float(dw), 6),
            }
            for (gx, gy), dw in zip(refined_goals, w)
        ],
    }

    out_path = Path(__file__).resolve().parent / "recovered.json"
    out_path.write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
