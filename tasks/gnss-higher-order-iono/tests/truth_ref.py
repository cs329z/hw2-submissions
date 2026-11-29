"""High-precision truth (scipy adaptive quadrature) for the hidden cases. Offline only."""
import numpy as np
from scipy.integrate import quad

C = 299_792_458.0
E = 1.602176634e-19
ME = 9.1093837015e-31
EPS0 = 8.8541878128e-12
F1, F2 = 1575.42e6, 1227.60e6
RE = 6_371_000.0
WGS_A, WGS_F = 6378137.0, 1 / 298.257223563
KP = E**2 / (4 * np.pi**2 * EPS0 * ME)      # f_N^2 = KP * N   (~80.6)
KB = E / (2 * np.pi * ME)                    # f_B = KB * |B|

def geodetic_to_ecef(lat, lon, h):
    lat, lon = np.radians(lat), np.radians(lon)
    e2 = WGS_F * (2 - WGS_F)
    n = WGS_A / np.sqrt(1 - e2 * np.sin(lat)**2)
    return np.array([(n + h) * np.cos(lat) * np.cos(lon), (n + h) * np.cos(lat) * np.sin(lon), (n * (1 - e2) + h) * np.sin(lat)])

def density(r, m):
    rn = np.linalg.norm(r); h = rn - RE
    B = bfield(r, m); up = r / rn
    bz = B @ up; bh = np.linalg.norm(B - bz * up)
    incl = np.arctan2(-bz, bh)                                    # inclination, positive down
    phi = np.arcsin(r[2] / rn)
    mu = np.degrees(np.arctan(incl / np.sqrt(np.cos(phi))))       # Rawer modip
    nm = m["NmF2_m3"] * np.exp(m["grad_per_deg"] * (mu - m["mu0_deg"]))
    z = (h - m["hmF2_m"]) / m["HF2_m"]
    nf2 = nm * np.exp(0.5 * (1 - z - np.exp(-z))) if z > -40 else 0.0
    npl = m["Np_m3"] * np.exp(-(h - 1.0e6) / m["Hp_m"])
    return nf2 + npl

A_REF = 6_371_200.0
S3 = np.sqrt(3.0)

def potential(r, m):
    """IGRF-convention scalar potential (nT m) of the degree-2 internal field."""
    rn = np.linalg.norm(r); c = r[2] / rn; s = np.sqrt(max(0.0, 1 - c * c)); lam = np.arctan2(r[1], r[0])
    terms = [(1, 0, m["g10_nT"], 0.0, c), (1, 1, m["g11_nT"], m["h11_nT"], s),
             (2, 0, m["g20_nT"], 0.0, 0.5 * (3 * c * c - 1)), (2, 1, m["g21_nT"], m["h21_nT"], S3 * s * c),
             (2, 2, m["g22_nT"], m["h22_nT"], 0.5 * S3 * s * s)]
    return sum(A_REF * (A_REF / rn) ** (n + 1) * (g * np.cos(k * lam) + h * np.sin(k * lam)) * P
               for n, k, g, h, P in terms)

def bfield(r, m, step=2.0):
    """B = -grad V by central differences in ECEF (T)."""
    g = np.zeros(3)
    for i in range(3):
        e = np.zeros(3); e[i] = step
        g[i] = (potential(r + e, m) - potential(r - e, m)) / (2 * step)
    return -1e-9 * g

def n_phase(f, N, B, k):
    X = KP * N / f**2
    bn = np.linalg.norm(B)
    Y = KB * bn / f
    cos = np.dot(B, k) / bn
    YL, YT2 = Y * cos, Y**2 * (1 - cos**2)
    sg = 1.0 if YL >= 0 else -1.0
    den = 1 - YT2 / (2 * (1 - X)) - sg * np.sqrt(YT2**2 / (4 * (1 - X)**2) + YL**2)
    n2m1 = -X / den              # n^2 - 1
    return n2m1 / (np.sqrt(1 + n2m1) + 1)   # n - 1, computed stably

def n_group_m1(f, N, B, k, rel=1e-4):
    df = f * rel
    dn = (n_phase(f + df, N, B, k) - n_phase(f - df, N, B, k)) / (2 * df)
    return n_phase(f, N, B, k) + f * dn

def link(rx, sat, m):
    d = sat - rx; L = np.linalg.norm(d); k = -d / L   # propagation: sat -> rx
    def pt(s): return rx + d * (s / L)
    # breakpoints in s at altitudes around the layer
    hs = [m["hmF2_m"] + a * m["HF2_m"] for a in (-3, -1, 0, 1, 3, 8)] + [2e6, 5e6, 1e7]
    def s_at(h):
        # solve |rx + u d|-RE = h for u in [0,1]
        a = d @ d; b = 2 * rx @ d; c = rx @ rx - (RE + h)**2
        disc = b * b - 4 * a * c
        if disc < 0: return None
        u = (-b + np.sqrt(disc)) / (2 * a)
        return u * L if 0 < u < 1 else None
    pts = sorted(s for s in (s_at(h) for h in hs) if s is not None)
    def integ(fun):
        tot, a = 0.0, 0.0
        for b in pts + [L]:
            v, _ = quad(fun, a, b, limit=400, epsabs=1e-9, epsrel=1e-12); tot += v; a = b
        return tot
    stec = integ(lambda s: density(pt(s), m)) / 1e16
    out = {"stec_tecu": stec}
    for name, f in (("L1", F1), ("L2", F2)):
        out[f"code_{name}_m"] = integ(lambda s: n_group_m1(f, density(pt(s), m), bfield(pt(s), m), k))
        out[f"phase_{name}_m"] = integ(lambda s: n_phase(f, density(pt(s), m), bfield(pt(s), m), k))
    g = F1**2 / (F1**2 - F2**2); h_ = F2**2 / (F1**2 - F2**2)
    out["if_code_m"] = g * out["code_L1_m"] - h_ * out["code_L2_m"]
    out["if_phase_m"] = g * out["phase_L1_m"] - h_ * out["phase_L2_m"]
    return out
