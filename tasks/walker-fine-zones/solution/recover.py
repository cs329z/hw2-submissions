"""Oracle: recover the walker's goals, desires and distance exponent from heading queries.

1. Query a grid. A goal is a sink of the heading field, so the headings wind once around a
   grid cell that contains a goal. A weak goal can share its cell with the saddle point next to
   it, which cancels the winding, so the grid alone misses weak goals.
2. Sharpen each goal's position from headings queried right next to it.
3. For fixed positions and exponent, "heading is parallel to the summed pull" is linear in the
   desires, so they come from a null-space problem. Scan the exponent, then polish everything
   jointly with Levenberg-Marquardt on the angular residuals of all queries.
4. Headings the fitted model cannot explain betray a missing goal: survey a fine grid around the
   worst residual, add the sink found there, refit, and repeat until the residuals are rounding noise.
"""
import json
import math

import numpy as np

from walker import heading

GRID = 80


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def survey(x0=0.0, x1=1.0, y0=0.0, y1=1.0, n=GRID):
    xs, ys = np.linspace(x0, x1, n), np.linspace(y0, y1, n)
    ang = np.array([[math.radians(heading(x, y)) for x in xs] for y in ys])  # ang[iy, ix]
    turn = (wrap(ang[:-1, 1:] - ang[:-1, :-1]) + wrap(ang[1:, 1:] - ang[:-1, 1:])
            + wrap(ang[1:, :-1] - ang[1:, 1:]) + wrap(ang[:-1, :-1] - ang[1:, :-1]))
    sinks = [((xs[ix] + xs[ix + 1]) / 2, (ys[iy] + ys[iy + 1]) / 2)
             for iy, ix in zip(*np.where(np.rint(turn / (2 * np.pi)) == 1))]
    X, Y = np.meshgrid(xs, ys)
    return sinks, np.column_stack([X.ravel(), Y.ravel()]), ang.ravel()


def sharpen(g, rounds=4, r=0.0015):
    """Headings next to a goal point almost straight at it."""
    pts, angs = [], []
    for _ in range(rounds):
        A, b = np.zeros((2, 2)), np.zeros(2)
        for t in np.linspace(0, 2 * np.pi, 8, endpoint=False):
            x = min(1.0, max(0.0, g[0] + r * math.cos(t)))
            y = min(1.0, max(0.0, g[1] + r * math.sin(t)))
            a = math.radians(heading(x, y))
            pts.append((x, y))
            angs.append(a)
            u = np.array([math.cos(a), math.sin(a)])
            P = np.eye(2) - np.outer(u, u)
            A += P
            b += P @ np.array([x, y])
        g = np.linalg.solve(A, b)
    return g, pts, angs


def basis(pos, p, pts):
    """Pull of a unit-desire goal at every query point: shape (n_points, n_goals, 2)."""
    diff = pos[None, :, :] - pts[:, None, :]
    dist = np.maximum(np.linalg.norm(diff, axis=2), 1e-12)
    return diff / dist[:, :, None] ** (p + 1)


def desires_for(pos, p, pts, u):
    f = basis(pos, p, pts)
    cross = f[:, :, 0] * u[:, None, 1] - f[:, :, 1] * u[:, None, 0]
    cross /= np.linalg.norm(f, axis=2).max(axis=1)[:, None]  # keep points next to a goal from dominating
    w = np.linalg.svd(cross, full_matrices=False)[2][-1]
    w = w * np.sign(w[np.argmax(np.abs(w))])
    return w, float(np.sum((cross @ w) ** 2))


def residuals(theta, K, pts, ang):
    pos, w, p = theta[:2 * K].reshape(K, 2), theta[2 * K:3 * K], theta[-1]
    total = np.einsum('nkd,k->nd', basis(pos, p, pts), w)
    return wrap(np.arctan2(total[:, 1], total[:, 0]) - ang)


def polish(theta, K, pts, ang, steps=40):
    free = [i for i in range(len(theta)) if i != 2 * K + int(np.argmax(theta[2 * K:3 * K]))]  # fix the scale
    r = residuals(theta, K, pts, ang)
    cost, lam = float(r @ r), 1e-3
    for _ in range(steps):
        J = np.empty((len(r), len(free)))
        for c, i in enumerate(free):
            step = np.zeros_like(theta)
            step[i] = 1e-7
            J[:, c] = (residuals(theta + step, K, pts, ang) - r) / 1e-7
        JTJ, g = J.T @ J, J.T @ r
        while lam < 1e8:
            delta = np.linalg.solve(JTJ + lam * np.diag(np.diag(JTJ)), -g)
            trial = theta.copy()
            trial[free] += delta
            r2 = residuals(trial, K, pts, ang)
            if float(r2 @ r2) < cost:
                theta, r, cost, lam = trial, r2, float(r2 @ r2), lam / 5
                break
            lam *= 5
        else:
            break
    return theta


def fit(pos, pts, ang):
    K = len(pos)
    keep = np.min(np.linalg.norm(pts[:, None, :] - pos[None, :, :], axis=2), axis=1) > 5e-4
    pts, ang = pts[keep], ang[keep]
    u = np.column_stack([np.cos(ang), np.sin(ang)])
    p0 = min(np.linspace(0.8, 3.2, 49), key=lambda p: desires_for(pos, p, pts, u)[1])
    w0 = desires_for(pos, p0, pts, u)[0]
    theta = polish(np.concatenate([pos.ravel(), w0, [p0]]), K, pts, ang)
    return theta, pts, residuals(theta, K, pts, ang)


def recover():
    sinks, pts, ang = survey()
    pos = []

    def add(s):
        nonlocal pts, ang
        g, p_, a_ = sharpen(np.array(s))
        pts = np.vstack([pts, np.array(p_)])
        ang = np.concatenate([ang, np.array(a_)])
        if any(np.linalg.norm(g - known) < 0.002 for known in pos):
            return  # neighbouring cells can both flag the same goal
        toward = [wrap(math.atan2(g[1] - y, g[0] - x) - a) for (x, y), a in zip(p_[-8:], a_[-8:])]
        if max(abs(t) for t in toward) < math.radians(45):  # a real goal draws every nearby heading
            pos.append(g)

    for s in sinks:
        add(s)
    searched = []
    for _ in range(25):
        theta, used, res = fit(np.array(pos), pts, ang)
        order = np.argsort(-np.abs(res))
        spot = next((used[i] for i in order[:600] if abs(res[i]) > math.radians(0.05)
                     and all(np.linalg.norm(used[i] - c) > 0.008 for c in searched)
                     and all(np.linalg.norm(used[i] - g) > 0.012 for g in pos)), None)
        if spot is None:
            break
        searched.append(spot)
        h = 0.01
        box = [max(0.0, spot[0] - h), min(1.0, spot[0] + h), max(0.0, spot[1] - h), min(1.0, spot[1] + h)]
        found, p_, a_ = survey(*box, n=17)
        pts, ang = np.vstack([pts, p_]), np.concatenate([ang, a_])
        for s in found:
            add(s)
    while True:  # a candidate that is not a goal ends up with no desire in the joint fit: drop it
        K = len(pos)
        w = theta[2 * K:3 * K] / theta[2 * K:3 * K].max()
        if w.min() >= 0.001:
            break
        pos = [g for g, d in zip(pos, w) if d >= 0.001]
        theta = fit(np.array(pos), pts, ang)[0]
    pos, p = theta[:2 * K].reshape(K, 2), float(theta[-1])
    return dict(p=p, goals=[dict(x=float(g[0]), y=float(g[1]), desire=float(d)) for g, d in zip(pos, w)])


if __name__ == '__main__':
    with open('/app/recovered.json', 'w') as handle:
        json.dump(recover(), handle, indent=1)
