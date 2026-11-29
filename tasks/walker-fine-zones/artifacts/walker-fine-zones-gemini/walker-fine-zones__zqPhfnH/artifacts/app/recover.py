import json
import math
from pathlib import Path
import numpy as np
from scipy.optimize import minimize, minimize_scalar
from walker import heading


def recover():
    cache = {}

    def q_heading(x, y):
        x = max(0.0, min(1.0, float(x)))
        y = max(0.0, min(1.0, float(y)))
        key = (round(x, 7), round(y, 7))
        if key not in cache:
            cache[key] = heading(x, y)
        return cache[key]

    def refine_goal(gx, gy):
        for r in [0.0006, 0.0002]:
            A, b = [], []
            for angle in np.linspace(0, 360, 16, endpoint=False):
                rad = math.radians(angle)
                px = max(0.0001, min(0.9999, gx + r * math.cos(rad)))
                py = max(0.0001, min(0.9999, gy + r * math.sin(rad)))
                h = math.radians(q_heading(px, py))
                A.append([math.sin(h), -math.cos(h)])
                b.append(px * math.sin(h) - py * math.cos(h))
            est, _, _, _ = np.linalg.lstsq(A, b, rcond=None)
            gx, gy = float(est[0]), float(est[1])
        return gx, gy

    def is_sink(gx, gy, r=0.0005):
        dots = []
        for angle in np.linspace(0, 360, 8, endpoint=False):
            rad = math.radians(angle)
            px = max(0.0001, min(0.9999, gx + r * math.cos(rad)))
            py = max(0.0001, min(0.9999, gy + r * math.sin(rad)))
            h = math.radians(q_heading(px, py))
            dot = math.cos(h) * (-math.cos(rad)) + math.sin(h) * (-math.sin(rad))
            dots.append(dot)
        return min(dots) > 0.5

    def trace_to_goal(sx, sy, known_goals):
        x, y = sx, sy
        step = 0.03
        for _ in range(60):
            for gx, gy in known_goals:
                if math.hypot(x - gx, y - gy) < 0.01:
                    return None
            h = q_heading(x, y)
            if h == 0.0:
                return (x, y)
            rad = math.radians(h)
            nx = max(0.0001, min(0.9999, x + step * math.cos(rad)))
            ny = max(0.0001, min(0.9999, y + step * math.sin(rad)))
            nh = q_heading(nx, ny)
            nrad = math.radians(nh)
            dot = math.cos(rad) * math.cos(nrad) + math.sin(rad) * math.sin(nrad)
            if dot < 0:
                step /= 2
                if step < 0.0005:
                    return (nx, ny)
            else:
                x, y = nx, ny
        return (x, y)

    known_goals = []

    # Step 1: Initial exploration with a grid of starting points
    for sx in np.linspace(0.15, 0.85, 11):
        for sy in np.linspace(0.15, 0.85, 11):
            res = trace_to_goal(sx, sy, known_goals)
            if res is not None:
                gx, gy = refine_goal(res[0], res[1])
                if is_sink(gx, gy):
                    if not any(math.hypot(gx - egx, gy - egy) < 0.05 for egx, egy in known_goals):
                        known_goals.append((gx, gy))

    # Grid for residual checking: 33x33 across the arena
    grid_pts = []
    for x in np.linspace(0.1, 0.9, 33):
        for y in np.linspace(0.1, 0.9, 33):
            grid_pts.append((x, y, math.radians(q_heading(x, y))))
    grid_pts = np.array(grid_pts)

    def fit_parameters(goals_list, fit_pts):
        M = len(goals_list)
        if M == 1:
            return 2.0, np.array([1.0])

        def get_A(p_val):
            A = []
            for x, y, h in fit_pts:
                row = []
                for gx, gy in goals_list:
                    dx, dy = gx - x, gy - y
                    dist = math.hypot(dx, dy)
                    coeff = ((dx * math.sin(h)) - (dy * math.cos(h))) / (dist ** (p_val + 1))
                    row.append(coeff)
                A.append(row)
            A = np.array(A)
            return A / np.linalg.norm(A, axis=1, keepdims=True)

        res_init = minimize_scalar(lambda p: np.linalg.svd(get_A(p))[1][-1], bounds=(1.0, 3.0), method='bounded')
        p_init = res_init.x
        A_norm = get_A(p_init)
        _, _, vh = np.linalg.svd(A_norm)
        w_init = vh[-1]
        if np.mean(w_init) < 0:
            w_init = -w_init
        w_init = np.maximum(w_init, 1e-4)
        w_init = w_init / np.max(w_init)

        def loss(params):
            p_val = params[0]
            log_w = params[1:]
            w_vec = np.exp(log_w)
            w_vec = w_vec / np.max(w_vec)
            px = np.zeros(len(fit_pts))
            py = np.zeros(len(fit_pts))
            for k, (gx, gy) in enumerate(goals_list):
                dx = gx - fit_pts[:, 0]
                dy = gy - fit_pts[:, 1]
                dist = np.hypot(dx, dy)
                coeff = w_vec[k] / (dist ** (p_val + 1))
                px += coeff * dx
                py += coeff * dy
            h_pred = np.arctan2(py, px)
            diff = np.arctan2(np.sin(h_pred - fit_pts[:, 2]), np.cos(h_pred - fit_pts[:, 2]))
            return np.mean(diff ** 2)

        init_params = np.zeros(1 + M)
        init_params[0] = p_init
        init_params[1:] = np.log(w_init)
        res_ref = minimize(loss, init_params, method='L-BFGS-B', bounds=[(1.0, 3.0)] + [(-10.0, 0.0)] * M)
        opt_p = res_ref.x[0]
        opt_w = np.exp(res_ref.x[1:])
        opt_w = opt_w / np.max(opt_w)
        return opt_p, opt_w

    # Step 2: Search for any missing goals using residual heading errors
    while len(known_goals) < 10:
        all_cache_pts = []
        for (x, y), h in cache.items():
            if min(math.hypot(x - gx, y - gy) for gx, gy in known_goals) > 0.005:
                all_cache_pts.append((x, y, math.radians(h)))
        all_cache_pts = np.array(all_cache_pts)

        p_cur, w_cur = fit_parameters(known_goals, all_cache_pts)

        residuals = []
        for x, y, h_rad in grid_pts:
            if min(math.hypot(x - gx, y - gy) for gx, gy in known_goals) < 0.03:
                continue
            px = sum(w * (gx - x) / (math.hypot(gx - x, gy - y) ** (p_cur + 1)) for (gx, gy), w in zip(known_goals, w_cur))
            py = sum(w * (gy - y) / (math.hypot(gx - x, gy - y) ** (p_cur + 1)) for (gx, gy), w in zip(known_goals, w_cur))
            hp = math.degrees(math.atan2(py, px))
            ht = math.degrees(h_rad)
            err = abs((ht - hp + 180) % 360 - 180)
            residuals.append((err, x, y))

        residuals.sort(key=lambda item: item[0], reverse=True)
        max_err = residuals[0][0] if residuals else 0.0
        if max_err < 0.3:
            break

        found_new = False
        for err, cx, cy in residuals[:8]:
            if err < 0.3:
                break
            for dx in [0, 0.01, -0.01, 0.02, -0.02]:
                for dy in [0, 0.01, -0.01, 0.02, -0.02]:
                    res = trace_to_goal(cx + dx, cy + dy, known_goals)
                    if res is not None:
                        gx, gy = refine_goal(res[0], res[1])
                        if is_sink(gx, gy) and all(math.hypot(gx - egx, gy - egy) > 0.05 for egx, egy in known_goals):
                            known_goals.append((gx, gy))
                            found_new = True
                            break
                if found_new:
                    break
            if found_new:
                break

            # If tracing did not find sink, try Nelder-Mead on residual
            def neg_res(pt):
                x = max(0.0001, min(0.9999, pt[0]))
                y = max(0.0001, min(0.9999, pt[1]))
                ht = q_heading(x, y)
                px = sum(w * (gx - x) / (math.hypot(gx - x, gy - y) ** (p_cur + 1)) for (gx, gy), w in zip(known_goals, w_cur))
                py = sum(w * (gy - y) / (math.hypot(gx - x, gy - y) ** (p_cur + 1)) for (gx, gy), w in zip(known_goals, w_cur))
                hp = math.degrees(math.atan2(py, px))
                return -abs((ht - hp + 180) % 360 - 180)

            opt = minimize(neg_res, [cx, cy], method="Nelder-Mead", options={"maxiter": 50, "xatol": 1e-4})
            gx, gy = refine_goal(opt.x[0], opt.x[1])
            if is_sink(gx, gy) and all(math.hypot(gx - egx, gy - egy) > 0.05 for egx, egy in known_goals):
                known_goals.append((gx, gy))
                found_new = True
                break

        if not found_new:
            break

    # Step 3: High-precision clean sampling near all discovered goals
    clean_pts = []
    for gx, gy in known_goals:
        for r in [0.005, 0.01, 0.02, 0.04, 0.08]:
            for a in np.linspace(0, 2 * math.pi, 12, endpoint=False):
                px = max(0.0001, min(0.9999, gx + r * math.cos(a)))
                py = max(0.0001, min(0.9999, gy + r * math.sin(a)))
                h = math.radians(q_heading(px, py))
                clean_pts.append((px, py, h))

    np.random.seed(42)
    for _ in range(400):
        rx, ry = np.random.uniform(0.1, 0.9, 2)
        if min(math.hypot(rx - gx, ry - gy) for gx, gy in known_goals) > 0.01:
            h = math.radians(q_heading(rx, ry))
            clean_pts.append((rx, ry, h))

    clean_pts = np.array(clean_pts)

    final_p, final_w = fit_parameters(known_goals, clean_pts)

    result = {
        "p": round(float(final_p), 6),
        "goals": [
            {"x": round(float(gx), 6), "y": round(float(gy), 6), "desire": round(float(w), 6)}
            for (gx, gy), w in zip(known_goals, final_w)
        ]
    }

    out_path = Path("/app/recovered.json")
    out_path.write_text(json.dumps(result, indent=1))
    return result


if __name__ == "__main__":
    recover()
