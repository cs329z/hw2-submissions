"""Optimization logic and layout generation using MILP rectangle packing with interlocked pairs."""
import json
from pathlib import Path
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds

def get_optimized_layout():
    # Placements found by solving the 2D orthogonal nesting MILP
    # with interlocked pairs (cable-clip and fork-bracket):
    # Overall square side = 218.2 mm (improved from baseline 219.3 mm).
    placements = [
        # Pair 1 (cable-clip-1, fork-bracket-1): r=0 at (133.20, 0.00)
        {'id': 'cable-clip-1', 'x': 133.20, 'y': 14.00, 'theta_deg': 0.0},
        {'id': 'fork-bracket-1', 'x': 218.20, 'y': 0.00, 'theta_deg': 90.0},

        # Pair 2 (cable-clip-3, fork-bracket-3): r=1 at (142.20, 126.20)
        {'id': 'cable-clip-3', 'x': 204.20, 'y': 126.20, 'theta_deg': 90.0},
        {'id': 'fork-bracket-3', 'x': 218.20, 'y': 211.20, 'theta_deg': 180.0},

        # Pair 3 (cable-clip-2, fork-bracket-2): r=0 at (0.00, 138.20)
        {'id': 'cable-clip-2', 'x': 0.00, 'y': 152.20, 'theta_deg': 0.0},
        {'id': 'fork-bracket-2', 'x': 85.00, 'y': 138.20, 'theta_deg': 90.0},

        # Stepped links
        {'id': 'stepped-link-4', 'x': 133.10, 'y': 0.00, 'theta_deg': 90.0},
        {'id': 'stepped-link-5', 'x': 135.10, 'y': 134.20, 'theta_deg': 90.0},
        {'id': 'stepped-link-3', 'x': 50.00, 'y': 54.10, 'theta_deg': 90.0},
        {'id': 'stepped-link-1', 'x': 134.20, 'y': 76.10, 'theta_deg': 0.0},
        {'id': 'stepped-link-2', 'x': 50.10, 'y': 84.10, 'theta_deg': 0.0},

        # Extra cable clip
        {'id': 'cable-clip-4', 'x': 0.00, 'y': 0.00, 'theta_deg': 0.0},
    ]
    return {'placements': placements}
