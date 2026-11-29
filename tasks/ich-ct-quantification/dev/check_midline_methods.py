"""Check that several reasonable midline estimates all give the expected side on every grading scan.

The oracle finds the patient's midline as the centroid of everything above -200 HU.
This script compares that with the bone centroid, the soft-tissue centroid, and the
midpoint of the head's width, so a correct solution that locates the midline differently
is still graded correct.

Usage (from the repository root):
    uv run --no-project --with nibabel==5.3.2 --with numpy==2.2.5 \
        python tasks/ich-ct-quantification/tests/make_variants.py \
        tasks/ich-ct-quantification/environment/cases /tmp/ich_cases
    uv run --no-project --with nibabel==5.3.2 --with numpy==2.2.5 \
        python tasks/ich-ct-quantification/dev/check_midline_methods.py \
        /tmp/ich_cases tasks/ich-ct-quantification/tests/expected.json
"""
import json, sys
from pathlib import Path
import nibabel as nib
import numpy as np

cases, expected = Path(sys.argv[1]), json.load(open(sys.argv[2]))

def as3d(a):
    """Drop trailing singleton dimensions so the array is 3-D."""
    while a.ndim > 3 and a.shape[-1] == 1:
        a = a[..., 0]
    return a

def world_x(aff, ijk):
    """Return the world x coordinate (mm) of voxel indices ijk under affine aff."""
    return ijk.astype(float) @ aff[0, :3] + aff[0, 3]

print(f"{'scan':18s} {'expected':8s} {'hem x':>7s} | midline x and margin (mm) for each method")
worst = 1e9
for case in sorted(p for p in cases.iterdir() if p.is_dir()):
    ct_img, m_img = nib.load(case / "ct.nii.gz"), nib.load(case / "hematoma_mask.nii.gz")
    aff = m_img.affine
    ct = as3d(ct_img.get_fdata(dtype=np.float32))
    hem_x = world_x(aff, np.argwhere(as3d(np.asarray(m_img.dataobj)) != 0)).mean()
    head = np.argwhere(ct > -200)[::3]
    hx = world_x(aff, head)
    methods = {
        "head centroid (>-200 HU)": hx.mean(),
        "bone centroid (>300 HU)": world_x(aff, np.argwhere(ct > 300)[::3]).mean(),
        "soft tissue (0-80 HU)": world_x(aff, np.argwhere((ct > 0) & (ct < 80))[::3]).mean(),
        "head width midpoint": (np.percentile(hx, 0.5) + np.percentile(hx, 99.5)) / 2,
    }
    exp = expected[case.name]["side"]
    cells = []
    for name, mid in methods.items():
        side = "right" if hem_x > mid else "left"
        margin = abs(hem_x - mid)
        worst = min(worst, margin) if side == exp else -1
        cells.append(f"{mid:6.1f} ({margin:4.1f}{'' if side == exp else ' WRONG'})")
    print(f"{case.name:18s} {exp:8s} {hem_x:7.1f} | " + "  ".join(cells))
print("methods:", ", ".join(methods))
print("ALL METHODS AGREE WITH EXPECTED SIDE, smallest margin %.1f mm" % worst if worst > 0 else "DISAGREEMENT FOUND")
