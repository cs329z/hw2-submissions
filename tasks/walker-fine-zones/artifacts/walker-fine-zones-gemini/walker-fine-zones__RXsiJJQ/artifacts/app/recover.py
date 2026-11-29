"""Recover walker goals, desires, and exponent from heading measurements."""
import json
import math
from pathlib import Path
import numpy as np
import scipy.optimize
from walker import heading

# Cache queries to avoid duplicate calls to heading()
_CACHE = {}


def query(x, y):
    """Query heading at (x, y), clamping to arena [0.0005, 0.9995]."""
    x = max(0.0005, min(0.9995, float(x)))
    y = max(0.0005, min(0.9995, float(y)))
    key = (round(x, 7), round(y, 7))
    if key not in _CACHE:
        _CACHE[key] = heading(x, y)
    return _CACHE[key]


def is_true_goal(gx, gy):
    """Check if (gx, gy) has winding number +360 (sink/goal, not saddle or artifact)."""
    angles = np.linspace(0, 2 * np.pi, 16, endpoint=False)
    hs = []
    r = 0.001
    for a in angles:
        qx = gx + r * math.cos(a)
        qy = gy + r * math.sin(a)
        hs.append(query(qx, qy))
    total_d = sum((hs[(k + 1) % 16] - hs[k] + 180) % 360 - 180 for k in range(16))
    return total_d > 180


def refine_goal(cx, cy):
    """Pinpoint goal location to sub-micron accuracy using multi-stage ray intersections."""
    for r in [0.001, 0.0002, 0.00003, 0.000005]:
        angles = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        A = []
        b = []
        for a in angles:
            qx = cx + r * math.cos(a)
            qy = cy + r * math.sin(a)
            th = query(qx, qy)
            rad = math.radians(th)
            s, c = math.sin(rad), math.cos(rad)
            A.append([-s, c])
            b.append(-s * qx + c * qy)
        sol, _, _, _ = np.linalg.lstsq(A, b, rcond=None)
        cx, cy = float(sol[0]), float(sol[1])
    return cx, cy


def trace_streamline(sx, sy, known_goals):
    """Trace along headings from (sx, sy) until approaching a goal."""
    x, y = sx, sy
    step_size = 0.015
    for _ in range(60):
        if known_goals and min(math.hypot(x - gx, y - gy) for gx, gy in known_goals) < 0.02:
            break
        th = query(x, y)
        rad = math.radians(th)
        nx = x + step_size * math.cos(rad)
        ny = y + step_size * math.sin(rad)
        if not (0.01 <= nx <= 0.99 and 0.01 <= ny <= 0.99):
            break
        new_th = query(nx, ny)
        diff = abs((new_th - th + 180) % 360 - 180)
        if diff > 60:
            step_size *= 0.5
            if step_size < 0.0003:
                x, y = nx, ny
                break
        else:
            x, y = nx, ny
    return x, y


def fit_model(current_goals, sample_pts):
    """Fit distance exponent p and desires w using non-linear least squares."""
    def loss(params):
        p_val = params[0]
        w_vals = params[1:]
        res = []
        for x, y, th in sample_pts:
            px = py = 0.0
            for (gx, gy), w in zip(current_goals, w_vals):
                dx, dy = gx - x, gy - y
                d = math.hypot(dx, dy)
                pull = w / (d**p_val)
                px += pull * dx / d
                py += pull * dy / d
            pred_th = math.atan2(py, px)
            diff = (pred_th - th + math.pi) % (2 * math.pi) - math.pi
            res.append(diff)
        return np.array(res)

    best_opt = None
    for init_p in [1.5, 2.0, 2.5]:
        init = [init_p] + [0.5] * len(current_goals)
        bounds = ([0.8] + [0.0001] * len(current_goals), [3.2] + [10.0] * len(current_goals))
        opt = scipy.optimize.least_squares(loss, init, bounds=bounds)
        if best_opt is None or opt.cost < best_opt.cost:
            best_opt = opt

    p_fit = float(best_opt.x[0])
    w_fit = best_opt.x[1:] / np.max(best_opt.x[1:])
    return p_fit, w_fit


def find_cell_and_refine(x_peak, y_peak):
    """Locate a missing goal within a local box around an error peak."""
    for offset in [0.0, 0.0008]:
        xs = np.arange(x_peak - 0.016 + offset, x_peak + 0.016 + offset + 0.0001, 0.002)
        ys = np.arange(y_peak - 0.016 + offset, y_peak + 0.016 + offset + 0.0001, 0.002)
        grid_h = {}
        for x in xs:
            for y in ys:
                grid_h[(round(x, 5), round(y, 5))] = query(x, y)
        for i in range(len(xs) - 1):
            for j in range(len(ys) - 1):
                c00 = (round(xs[i], 5), round(ys[j], 5))
                c10 = (round(xs[i + 1], 5), round(ys[j], 5))
                c11 = (round(xs[i + 1], 5), round(ys[j + 1], 5))
                c01 = (round(xs[i], 5), round(ys[j + 1], 5))
                corners = [grid_h[c00], grid_h[c10], grid_h[c11], grid_h[c01]]
                total_d = sum((corners[(k + 1) % 4] - corners[k] + 180) % 360 - 180 for k in range(4))
                if total_d > 180:
                    cx = 0.5 * (xs[i] + xs[i + 1])
                    cy = 0.5 * (ys[j] + ys[j + 1])
                    return cx, cy

    # Fallback: short streamline traces around the peak
    for sx in np.linspace(x_peak - 0.015, x_peak + 0.015, 9):
        for sy in np.linspace(y_peak - 0.015, y_peak + 0.015, 9):
            x, y = sx, sy
            for _ in range(25):
                th = query(x, y)
                rad = math.radians(th)
                x = x + 0.0004 * math.cos(rad)
                y = y + 0.0004 * math.sin(rad)
            if is_true_goal(x, y):
                return x, y

    return x_peak, y_peak


def main():
    # 1. Initial discovery via streamline tracing from 15x15 grid
    goals = []
    for sx in np.linspace(0.12, 0.88, 15):
        for sy in np.linspace(0.12, 0.88, 15):
            ep = trace_streamline(sx, sy, goals)
            if 0.08 <= ep[0] <= 0.92 and 0.08 <= ep[1] <= 0.92:
                if not any(math.hypot(ep[0] - gx, ep[1] - gy) < 0.05 for gx, gy in goals):
                    rx, ry = refine_goal(ep[0], ep[1])
                    if 0.09 <= rx <= 0.91 and 0.09 <= ry <= 0.91:
                        if not any(math.hypot(rx - gx, ry - gy) < 0.08 for gx, gy in goals):
                            if is_true_goal(rx, ry):
                                goals.append((rx, ry))

    # 2. Dense grid scan across the arena (81x81 = 6,561 points)
    scan_grid = []
    grid_data = {}
    for x in np.linspace(0.1, 0.9, 81):
        for y in np.linspace(0.1, 0.9, 81):
            scan_grid.append((x, y))
            grid_data[(round(x, 5), round(y, 5))] = query(x, y)

    sample_pts = [
        (x, y, math.radians(grid_data[(round(x, 5), round(y, 5))]))
        for x, y in scan_grid[::10]
    ]

    # 3. Discovery loop for any missing (e.g. weak) goals
    while len(goals) < 10:
        fit_pts = [
            p for p in sample_pts
            if min(math.hypot(p[0] - gx, p[1] - gy) for gx, gy in goals) >= 0.02
        ]
        p_fit, w_fit = fit_model(goals, fit_pts)

        max_err = 0.0
        max_pt = None
        for x, y in scan_grid:
            if min(math.hypot(x - gx, y - gy) for gx, gy in goals) < 0.05:
                continue
            th = grid_data[(round(x, 5), round(y, 5))]
            px = py = 0.0
            for (gx, gy), w in zip(goals, w_fit):
                dx, dy = gx - x, gy - y
                d = math.hypot(dx, dy)
                pull = w / (d**p_fit)
                px += pull * dx / d
                py += pull * dy / d
            pred_th = math.degrees(math.atan2(py, px))
            diff = abs((th - pred_th + 180) % 360 - 180)
            if diff > max_err:
                max_err = diff
                max_pt = (x, y)

        if max_err < 0.40:
            break

        c = find_cell_and_refine(max_pt[0], max_pt[1])
        rx, ry = refine_goal(c[0], c[1])
        if not any(math.hypot(rx - gx, ry - gy) < 0.08 for gx, gy in goals):
            if is_true_goal(rx, ry):
                goals.append((rx, ry))
            else:
                break
        else:
            break

    # 4. Final refinement of all goal positions
    goals = [refine_goal(gx, gy) for gx, gy in goals]

    # 5. Final high-precision fit for exponent p and desires
    final_pts = []
    for x in np.linspace(0.05, 0.95, 31):
        for y in np.linspace(0.05, 0.95, 31):
            if min(math.hypot(x - gx, y - gy) for gx, gy in goals) < 0.005:
                continue
            final_pts.append((x, y))

    for gx, gy in goals:
        for r in [0.005, 0.01, 0.02, 0.04]:
            for a in np.linspace(0, 2 * np.pi, 8, endpoint=False):
                qx = gx + r * math.cos(a)
                qy = gy + r * math.sin(a)
                final_pts.append((qx, qy))

    final_data = [(x, y, math.radians(query(x, y))) for x, y in final_pts]
    p_final, w_final = fit_model(goals, final_data)

    # 6. Format and save results
    result = {
        "p": round(float(p_final), 6),
        "goals": [
            {
                "x": round(float(gx), 8),
                "y": round(float(gy), 8),
                "desire": round(float(w), 8),
            }
            for (gx, gy), w in zip(goals, w_final)
        ],
    }

    out_path = Path(__file__).resolve().parent / "recovered.json"
    out_path.write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
