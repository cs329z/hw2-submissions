import json
import math
from pathlib import Path
import numpy as np
from scipy.optimize import minimize_scalar, least_squares
from walker import heading


def main():
    query_cache = {}

    def get_heading(x, y):
        key = (round(float(x), 8), round(float(y), 8))
        if key not in query_cache:
            query_cache[key] = heading(key[0], key[1])
        return query_cache[key]

    def bisect_reversal(p1, p2, h1, steps=8):
        for _ in range(steps):
            mid = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)
            h_mid = get_heading(mid[0], mid[1])
            diff = abs((h_mid - h1 + 180) % 360 - 180)
            if diff > 90:
                p2 = mid
            else:
                p1 = mid
        return ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)

    def verify_and_refine_goal(gx_approx, gy_approx):
        max_diff = 0.0
        pts = []
        for deg in range(0, 360, 45):
            rad = math.radians(deg)
            r = 0.0015
            x = min(0.999, max(0.001, gx_approx + r * math.cos(rad)))
            y = min(0.999, max(0.001, gy_approx + r * math.sin(rad)))
            h = get_heading(x, y)
            target = math.degrees(math.atan2(gy_approx - y, gx_approx - x))
            diff = abs((h - target + 180) % 360 - 180)
            max_diff = max(max_diff, diff)
            pts.append((x, y, h))

        if max_diff > 35.0:
            return None

        A, b = [], []
        for x, y, h in pts:
            rad = math.radians(h)
            s, c = math.sin(rad), math.cos(rad)
            A.append([-s, c])
            b.append(-s * x + c * y)
        res, _, _, _ = np.linalg.lstsq(A, b, rcond=None)
        rgx, rgy = float(res[0]), float(res[1])

        A, b = [], []
        for deg in range(0, 360, 45):
            rad = math.radians(deg)
            r = 0.0004
            x = min(0.999, max(0.001, rgx + r * math.cos(rad)))
            y = min(0.999, max(0.001, rgy + r * math.sin(rad)))
            h = get_heading(x, y)
            rad_h = math.radians(h)
            s, c = math.sin(rad_h), math.cos(rad_h)
            A.append([-s, c])
            b.append(-s * x + c * y)
        res, _, _, _ = np.linalg.lstsq(A, b, rcond=None)
        return float(res[0]), float(res[1])

    def trace(sx, sy, candidates, step=0.015, max_steps=80):
        cx, cy = sx, sy
        h = get_heading(cx, cy)
        for _ in range(max_steps):
            for gx, gy in candidates:
                if math.hypot(cx - gx, cy - gy) < 0.03:
                    return None
            rad = math.radians(h)
            nx = min(0.999, max(0.001, cx + step * math.cos(rad)))
            ny = min(0.999, max(0.001, cy + step * math.sin(rad)))
            nh = get_heading(nx, ny)
            diff = (nh - h + 180) % 360 - 180
            if abs(diff) > 90:
                return bisect_reversal((cx, cy), (nx, ny), h)
            cx, cy = nx, ny
            h = nh
        return None

    # Phase 1: Streamline search
    candidates = []
    grid_coords = np.linspace(0.06, 0.94, 25)
    for sx in grid_coords:
        for sy in grid_coords:
            res = trace(sx, sy, candidates)
            if res is not None:
                if not any(math.hypot(c[0] - res[0], c[1] - res[1]) < 0.04 for c in candidates):
                    refined = verify_and_refine_goal(res[0], res[1])
                    if refined is not None:
                        if not any(math.hypot(c[0] - refined[0], c[1] - refined[1]) < 0.04 for c in candidates):
                            candidates.append(refined)

    def solve_pw(goals):
        sample_pts = []
        for (x, y), h in query_cache.items():
            if any(math.hypot(x - gx, y - gy) < 0.005 for gx, gy in goals):
                continue
            sample_pts.append((x, y, h))

        if len(sample_pts) > 1000:
            indices = np.linspace(0, len(sample_pts) - 1, 1000, dtype=int)
            sample_pts = [sample_pts[i] for i in indices]

        M = len(sample_pts)
        K = len(goals)
        dxs = np.zeros((M, K))
        dys = np.zeros((M, K))
        dists = np.zeros((M, K))
        sin_h = np.zeros(M)
        cos_h = np.zeros(M)
        for i, (x, y, h) in enumerate(sample_pts):
            rad = math.radians(h)
            sin_h[i] = math.sin(rad)
            cos_h[i] = math.cos(rad)
            for k, (gx, gy) in enumerate(goals):
                dx = gx - x
                dy = gy - y
                d = math.hypot(dx, dy)
                dxs[i, k] = dx
                dys[i, k] = dy
                dists[i, k] = d

        def get_A(p_val):
            inv_d = 1.0 / (dists ** (p_val + 1))
            num = -sin_h[:, None] * dxs + cos_h[:, None] * dys
            return num * inv_d

        def obj(p_val):
            A = get_A(p_val)
            _, S, _ = np.linalg.svd(A)
            return S[-1]

        res = minimize_scalar(obj, bounds=(1.0, 3.0), method='bounded', options={'xatol': 1e-5})
        best_p = res.x
        A = get_A(best_p)
        _, _, Vt = np.linalg.svd(A)
        w_est = Vt[-1]
        if np.sum(w_est) < 0:
            w_est = -w_est
        w_est = np.maximum(w_est, 0.0)
        w_est = w_est / np.max(w_est)

        def residuals(params):
            p_curr = params[0]
            w_curr = params[1:]
            inv_d = 1.0 / (dists ** (p_curr + 1))
            px = np.sum(w_curr[None, :] * dxs * inv_d, axis=1)
            py = np.sum(w_curr[None, :] * dys * inv_d, axis=1)
            pred_rad = np.arctan2(py, px)
            true_rad = np.arctan2(sin_h, cos_h)
            return (pred_rad - true_rad + np.pi) % (2 * np.pi) - np.pi

        init_params = np.concatenate([[best_p], w_est])
        bounds_lower = [1.0] + [0.0] * K
        bounds_upper = [3.0] + [np.inf] * K
        opt_res = least_squares(residuals, init_params, bounds=(bounds_lower, bounds_upper), ftol=1e-7, xtol=1e-7)
        final_p = float(opt_res.x[0])
        final_w = opt_res.x[1:]
        final_w = final_w / np.max(final_w)
        return final_p, final_w

    # Phase 2: Residual check and missing goal recovery
    probe_coords = np.linspace(0.06, 0.94, 25)
    while len(candidates) < 10:
        p_curr, w_curr = solve_pw(candidates)
        high_err_pts = []
        max_err = 0.0
        for px in probe_coords:
            for py in probe_coords:
                if any(math.hypot(px - gx, py - gy) < 0.02 for gx, gy in candidates):
                    continue
                th = get_heading(px, py)
                kx = ky = 0.0
                for k, (gx, gy) in enumerate(candidates):
                    dx = gx - px
                    dy = gy - py
                    d = math.hypot(dx, dy)
                    pull = w_curr[k] / (d ** p_curr)
                    kx += pull * dx / d
                    ky += pull * dy / d
                pred_h = math.degrees(math.atan2(ky, kx))
                err = abs((th - pred_h + 180) % 360 - 180)
                if err > max_err:
                    max_err = err
                if err > 1.0:
                    high_err_pts.append((px, py, th, kx, ky, err))

        if max_err < 0.05 or not high_err_pts:
            break

        high_err_pts.sort(key=lambda item: item[5], reverse=True)
        top_x, top_y = high_err_pts[0][0], high_err_pts[0][1]

        def missing_loss(params):
            mgx, mgy, log_w = params
            mw = 10 ** log_w
            res = []
            for x, y, th, kx, ky, _ in high_err_pts:
                dx = mgx - x
                dy = mgy - y
                d = math.hypot(dx, dy)
                if d < 1e-4:
                    d = 1e-4
                pull = mw / (d ** p_curr)
                tot_x = kx + pull * dx / d
                tot_y = ky + pull * dy / d
                pred_h = math.degrees(math.atan2(tot_y, tot_x))
                diff = (th - pred_h + 180) % 360 - 180
                res.append(diff)
            return np.array(res)

        opt = least_squares(missing_loss, [top_x, top_y, -2.5], bounds=([0.05, 0.05, -3.0], [0.95, 0.95, 0.0]), ftol=1e-4)
        cand_x, cand_y = float(opt.x[0]), float(opt.x[1])
        refined = verify_and_refine_goal(cand_x, cand_y)

        # Fallback if fit didn't verify: trace locally around top error point
        if refined is None:
            for ox in np.linspace(-0.03, 0.03, 5):
                for oy in np.linspace(-0.03, 0.03, 5):
                    sx = min(0.99, max(0.01, top_x + ox))
                    sy = min(0.99, max(0.01, top_y + oy))
                    res = trace(sx, sy, candidates, step=0.005, max_steps=100)
                    if res is not None:
                        refined = verify_and_refine_goal(res[0], res[1])
                        if refined is not None:
                            break
                if refined is not None:
                    break

        if refined is not None:
            if not any(math.hypot(c[0] - refined[0], c[1] - refined[1]) < 0.04 for c in candidates):
                candidates.append(refined)
            else:
                break
        else:
            break

    # Final solve
    final_p, final_w = solve_pw(candidates)

    out = {
        "p": float(final_p),
        "goals": [
            {"x": float(g[0]), "y": float(g[1]), "desire": float(w)}
            for g, w in zip(candidates, final_w)
        ]
    }

    out_path = Path(__file__).resolve().parent / "recovered.json"
    out_path.write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
