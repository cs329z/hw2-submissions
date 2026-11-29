"""Readers and writers for hoiono's file formats (README sections 2 and 7)."""

import csv
import json

import numpy as np

OUTPUT_COLUMNS = ["link_id", "stec_tecu", "code_L1_m", "code_L2_m",
                  "phase_L1_m", "phase_L2_m", "if_code_m", "if_phase_m"]
_FLOAT_COLUMNS = ["rx_lat_deg", "rx_lon_deg", "rx_height_m", "sat_x_m", "sat_y_m", "sat_z_m"]


def read_links(path):
    """Links file -> dict of arrays (link_id as str, the rest as float)."""
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    links = {"link_id": np.array([r["link_id"] for r in rows])}
    for name in _FLOAT_COLUMNS:
        links[name] = np.array([float(r[name]) for r in rows])
    return links


def read_model(path):
    with open(path) as f:
        return {k: float(v) for k, v in json.load(f).items()}


def write_output(path, rows):
    """rows: list of dicts with the OUTPUT_COLUMNS keys, one per link."""
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(OUTPUT_COLUMNS)
        for r in rows:
            w.writerow([r["link_id"]] + [f"{float(r[c]):.9f}" for c in OUTPUT_COLUMNS[1:]])
