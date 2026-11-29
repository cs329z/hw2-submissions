"""Generate the hidden test cases (tests/cases.json) and the public example data.

Offline only (needs scipy): truth comes from truth_ref.py, adaptive quadrature of
the exact Appleton-Hartree indices. Run from the task directory:
    uv run --with numpy==2.2.5 --with scipy python tests/make_cases.py
"""
import csv, json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import truth_ref as tr  # noqa: E402

# degree-1 and degree-2 Gauss coefficients close to IGRF-14 for 2025 (nT)
IGRF_2025 = {"g10_nT": -29350.0, "g11_nT": -1410.0, "h11_nT": 4545.0, "g20_nT": -2556.0,
             "g21_nT": 2951.0, "h21_nT": -3133.0, "g22_nT": 1649.0, "h22_nT": -815.0}
COLS = ["stec_tecu", "code_L1_m", "code_L2_m", "phase_L1_m", "phase_L2_m", "if_code_m", "if_phase_m"]

# (name, seed, station lat, lon, height, NmF2 range)
SCENARIOS = [
    ("fairbanks", 71_001, 64.86, -147.85, 135.0, (0.6e12, 1.2e12)),
    ("tromso", 71_002, 69.66, 18.94, 100.0, (0.5e12, 1.0e12)),
    ("boulder", 71_003, 40.01, -105.27, 1650.0, (0.8e12, 1.6e12)),
    ("singapore", 71_004, 1.35, 103.82, 20.0, (2.2e12, 3.0e12)),
    ("nairobi", 71_005, -1.29, 36.82, 1795.0, (2.0e12, 2.8e12)),
    ("hobart", 71_006, -42.88, 147.33, 50.0, (0.7e12, 1.4e12)),
    ("mcmurdo", 71_007, -77.85, 166.67, 10.0, (0.4e12, 0.9e12)),
    ("kauai", 71_008, 22.13, -159.66, 1160.0, (1.2e12, 2.2e12)),   # near the antimeridian
]
EXAMPLE = ("example", 70_000, 47.07, 15.49, 538.0, (1.0e12, 1.6e12))
N_LINKS = 14


def make_model(rng, nm_range, lat):
    return {
        "NmF2_m3": float(rng.uniform(*nm_range)),
        "hmF2_m": float(rng.uniform(260e3, 420e3)),
        "HF2_m": float(rng.uniform(40e3, 75e3)),
        "grad_per_deg": float(rng.uniform(-0.02, 0.02)),
        "mu0_deg": float(rng.uniform(-30, 30)),
        "Np_m3": float(rng.uniform(1e9, 5e9)),
        "Hp_m": float(rng.uniform(2000e3, 5000e3)),
        **{k: float(v * rng.uniform(0.85, 1.15)) for k, v in IGRF_2025.items()},
    }


def make_links(rng, lat, lon, h):
    rx = tr.geodetic_to_ecef(lat, lon, h)
    la, lo = np.radians(lat), np.radians(lon)
    e = np.array([-np.sin(lo), np.cos(lo), 0.0])
    n = np.array([-np.sin(la) * np.cos(lo), -np.sin(la) * np.sin(lo), np.cos(la)])
    u = np.array([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)])
    links = []
    els = np.concatenate([[10.5, 12.0, 15.0, 88.0], rng.uniform(10.0, 90.0, N_LINKS - 4)])
    for i, el_deg in enumerate(els):
        az, el = np.radians(rng.uniform(0, 360)), np.radians(el_deg)
        d = np.cos(el) * np.sin(az) * e + np.cos(el) * np.cos(az) * n + np.sin(el) * u
        R = rng.uniform(25.5e6, 27.9e6)                 # GPS orbit radius, m
        b = 2 * rx @ d; c = rx @ rx - R * R
        sat = rx + (-b + np.sqrt(b * b - 4 * c)) / 2 * d
        links.append({"link_id": f"L{i:02d}", "rx_lat_deg": lat, "rx_lon_deg": lon, "rx_height_m": h,
                      "sat_x_m": float(sat[0]), "sat_y_m": float(sat[1]), "sat_z_m": float(sat[2])})
    return rx, links


def build(spec):
    name, seed, lat, lon, h, nm = spec
    rng = np.random.default_rng(seed)
    model = make_model(rng, nm, lat)
    rx, links = make_links(rng, lat, lon, h)
    truth = []
    for L in links:
        sat = np.array([L["sat_x_m"], L["sat_y_m"], L["sat_z_m"]])
        o = tr.link(rx, sat, model)
        truth.append({"link_id": L["link_id"], **{c: o[c] for c in COLS}})
    return {"name": name, "model": model, "links": links, "truth": truth}


def write_links(path, links):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(links[0]))
        w.writeheader()
        for L in links:
            w.writerow({k: (f"{v:.4f}" if isinstance(v, float) else v) for k, v in L.items()})


if __name__ == "__main__":
    cases = [build(s) for s in SCENARIOS]
    # truth must be computed from the exact values written to links.csv
    for c in cases:
        for L in c["links"]:
            for k in ("sat_x_m", "sat_y_m", "sat_z_m"):
                L[k] = round(L[k], 4)
    cases = [dict(c, truth=[{"link_id": L["link_id"], **{k: v for k, v in tr.link(
        tr.geodetic_to_ecef(L["rx_lat_deg"], L["rx_lon_deg"], L["rx_height_m"]),
        np.array([L["sat_x_m"], L["sat_y_m"], L["sat_z_m"]]), c["model"]).items() if k in COLS}}
        for L in c["links"]]) for c in cases]
    (HERE / "cases.json").write_text(json.dumps(cases, indent=1))
    ex = build(EXAMPLE)
    for L in ex["links"]:
        for k in ("sat_x_m", "sat_y_m", "sat_z_m"):
            L[k] = round(L[k], 4)
    app = HERE.parent / "environment" / "app"
    write_links(app / "data" / "example_links.csv", ex["links"])
    (app / "data" / "example_model.json").write_text(json.dumps(ex["model"], indent=2) + "\n")
    with open(app / "reference" / "example_stec.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["link_id", "stec_tecu"])
        for L in ex["links"]:
            rx = tr.geodetic_to_ecef(L["rx_lat_deg"], L["rx_lon_deg"], L["rx_height_m"])
            o = tr.link(rx, np.array([L["sat_x_m"], L["sat_y_m"], L["sat_z_m"]]), ex["model"])
            w.writerow([L["link_id"], f"{o['stec_tecu']:.6f}"])
    print(f"wrote {len(cases)} hidden scenarios, {sum(len(c['links']) for c in cases)} links")
