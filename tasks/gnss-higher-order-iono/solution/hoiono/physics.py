"""Reference implementation: exact magneto-ionic delays along straight GNSS links.

numpy only. Exact Appleton-Hartree phase index for the RHCP (R-mode for k || B)
wave, group index n + f dn/df by central difference, composite Gauss-Legendre
quadrature with nodes concentrated in the F2 layer.
"""

import numpy as np

C = 299_792_458.0
E_CHARGE = 1.602176634e-19
M_E = 9.1093837015e-31
EPS0 = 8.8541878128e-12
F1, F2 = 1575.42e6, 1227.60e6
R_E = 6_371_000.0
WGS_A, WGS_F = 6378137.0, 1.0 / 298.257223563

KP = E_CHARGE**2 / (4.0 * np.pi**2 * EPS0 * M_E)   # f_N^2 = KP * N
KB = E_CHARGE / (2.0 * np.pi * M_E)                # f_B  = KB * |B|

_GX, _GW = np.polynomial.legendre.leggauss(24)


def geodetic_to_ecef(lat_deg, lon_deg, h_m):
    lat, lon = np.radians(lat_deg), np.radians(lon_deg)
    e2 = WGS_F * (2.0 - WGS_F)
    n = WGS_A / np.sqrt(1.0 - e2 * np.sin(lat) ** 2)
    return np.array([(n + h_m) * np.cos(lat) * np.cos(lon),
                     (n + h_m) * np.cos(lat) * np.sin(lon),
                     (n * (1.0 - e2) + h_m) * np.sin(lat)])


def modip_deg(r, B):
    """Rawer's modified dip latitude: tan(mu) = I / sqrt(cos(phi)), I in radians (positive down)."""
    rn = np.linalg.norm(r, axis=-1)
    up = r / rn[..., None]
    bz = np.sum(B * up, axis=-1)
    bh = np.linalg.norm(B - bz[..., None] * up, axis=-1)
    incl = np.arctan2(-bz, bh)
    phi = np.arcsin(r[..., 2] / rn)
    return np.degrees(np.arctan(incl / np.sqrt(np.cos(phi))))


def density(r, m, B):
    """Electron density (m^-3) at ECEF points r (..., 3); B is the field there."""
    rn = np.linalg.norm(r, axis=-1)
    h = rn - R_E
    mu = modip_deg(r, B)
    nm = m["NmF2_m3"] * np.exp(m["grad_per_deg"] * (mu - m["mu0_deg"]))
    z = (h - m["hmF2_m"]) / m["HF2_m"]
    nf2 = np.where(z > -40.0, nm * np.exp(0.5 * (1.0 - z - np.exp(-np.clip(z, -40.0, None)))), 0.0)
    npl = m["Np_m3"] * np.exp(-(h - 1.0e6) / m["Hp_m"])
    return nf2 + npl


A_REF = 6_371_200.0   # IGRF reference radius, m
_S3 = np.sqrt(3.0)


def bfield(r, m):
    """Internal geomagnetic field (T) from degree-2 Gauss coefficients (nT), IGRF convention.

    V = a * sum_n (a/r)^(n+1) sum_m (g_nm cos m.lam + h_nm sin m.lam) P_n^m(cos th),
    Schmidt semi-normalized P_n^m without Condon-Shortley phase, B = -grad V.
    """
    x, y, z = r[..., 0], r[..., 1], r[..., 2]
    rn = np.linalg.norm(r, axis=-1)
    th = np.arccos(z / rn)
    lam = np.arctan2(y, x)
    c, s = np.cos(th), np.sin(th)
    g10, g11, h11 = m["g10_nT"], m["g11_nT"], m["h11_nT"]
    g20, g21, h21, g22, h22 = m["g20_nT"], m["g21_nT"], m["h21_nT"], m["g22_nT"], m["h22_nT"]
    c1, s1, c2, s2 = np.cos(lam), np.sin(lam), np.cos(2 * lam), np.sin(2 * lam)
    # P and dP/dtheta
    P = {(1, 0): c, (1, 1): s, (2, 0): 0.5 * (3 * c**2 - 1), (2, 1): _S3 * s * c, (2, 2): 0.5 * _S3 * s**2}
    dP = {(1, 0): -s, (1, 1): c, (2, 0): -3 * c * s, (2, 1): _S3 * (c**2 - s**2), (2, 2): _S3 * s * c}
    G = {(1, 0): (g10, 0.0, 0.0, 0.0), (1, 1): (g11 * c1 + h11 * s1, -g11 * s1 + h11 * c1, 1, 0),
         (2, 0): (g20, 0.0, 0, 0), (2, 1): (g21 * c1 + h21 * s1, -g21 * s1 + h21 * c1, 1, 0),
         (2, 2): (g22 * c2 + h22 * s2, 2 * (-g22 * s2 + h22 * c2), 2, 0)}
    br = bt = bl = 0.0
    for (n, mm), (gc, gd, _, _) in G.items():
        f = (A_REF / rn) ** (n + 2)
        br = br + (n + 1) * f * gc * P[(n, mm)]           # B_r = -dV/dr
        bt = bt - f * gc * dP[(n, mm)]                     # B_theta = -(1/r) dV/dtheta
        bl = bl - f * gd * P[(n, mm)] / s                  # B_lambda = -(1/(r sin th)) dV/dlam
    # spherical (r, theta, lambda) -> ECEF
    er = np.stack([s * c1, s * s1, c], axis=-1)
    et = np.stack([c * c1, c * s1, -s], axis=-1)
    el = np.stack([-s1, c1, np.zeros_like(c1)], axis=-1)
    return 1e-9 * (br[..., None] * er + bt[..., None] * et + bl[..., None] * el)


def n_minus_1(f, N, B, k):
    """Exact Appleton-Hartree phase index minus one, RHCP signal (no collisions)."""
    X = KP * N / f**2
    bn = np.linalg.norm(B, axis=-1)
    Y = KB * bn / f
    cos = (B @ k) / bn
    YL, YT2 = Y * cos, Y**2 * (1.0 - cos**2)
    sg = np.where(YL >= 0.0, 1.0, -1.0)
    den = 1.0 - YT2 / (2.0 * (1.0 - X)) - sg * np.sqrt(YT2**2 / (4.0 * (1.0 - X) ** 2) + YL**2)
    n2m1 = -X / den
    return n2m1 / (np.sqrt(1.0 + n2m1) + 1.0)


def ng_minus_1(f, N, B, k, rel=1e-4):
    df = f * rel
    dn = (n_minus_1(f + df, N, B, k) - n_minus_1(f - df, N, B, k)) / (2.0 * df)
    return n_minus_1(f, N, B, k) + f * dn


def _breakpoints(rx, d, L, m):
    hs = [m["hmF2_m"] + a * m["HF2_m"] for a in np.arange(-4.0, 16.01, 0.5)]
    hs += [1.5e6, 2e6, 3e6, 5e6, 8e6, 12e6, 16e6, 20e6]
    a = d @ d
    b = 2.0 * rx @ d
    s = [0.0, L]
    for h in hs:
        c = rx @ rx - (R_E + h) ** 2
        disc = b * b - 4.0 * a * c
        if disc < 0.0:
            continue
        u = (-b + np.sqrt(disc)) / (2.0 * a)
        if 0.0 < u < 1.0:
            s.append(u * L)
    return np.unique(s)


def link(rx, sat, m):
    d = sat - rx
    L = np.linalg.norm(d)
    k = -d / L                                   # propagation direction: satellite -> receiver
    edges = _breakpoints(rx, d, L, m)
    lo, hi = edges[:-1], edges[1:]
    s = (0.5 * (hi - lo))[:, None] * _GX[None, :] + (0.5 * (hi + lo))[:, None]
    w = ((0.5 * (hi - lo))[:, None] * _GW[None, :]).ravel()
    r = rx + (s.ravel() / L)[:, None] * d
    B = bfield(r, m)
    N = density(r, m, B)
    out = {"stec_tecu": float(w @ N) / 1e16}
    for name, f in (("L1", F1), ("L2", F2)):
        out[f"code_{name}_m"] = float(w @ ng_minus_1(f, N, B, k))
        out[f"phase_{name}_m"] = float(w @ n_minus_1(f, N, B, k))
    g1, g2 = F1**2 / (F1**2 - F2**2), F2**2 / (F1**2 - F2**2)
    out["if_code_m"] = g1 * out["code_L1_m"] - g2 * out["code_L2_m"]
    out["if_phase_m"] = g1 * out["phase_L1_m"] - g2 * out["phase_L2_m"]
    return out


def compute(links, model):
    """links: dict of arrays from io.read_links; model: dict from io.read_model."""
    rows = []
    for i in range(len(links["link_id"])):
        rx = geodetic_to_ecef(links["rx_lat_deg"][i], links["rx_lon_deg"][i], links["rx_height_m"][i])
        sat = np.array([links["sat_x_m"][i], links["sat_y_m"][i], links["sat_z_m"][i]])
        rows.append({"link_id": links["link_id"][i], **link(rx, sat, model)})
    return rows
