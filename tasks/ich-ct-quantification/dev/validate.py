"""Validate the ich-ct-quantification task end to end (development only, not part of the Harbor task).

Checks, in order:
  1. Synthetic images with known answers: voxel volume and slice spacing under
     gantry tilt, side under two different array orientations, the centroid,
     A and B on a rectangle (closed form), and the Kothari slice weights.
  2. An independently written implementation (different formulas and code
     paths) scores reward 1 through the real grader on all six grading cases
     (the two examples plus the hidden registry variants from tests/make_variants.py).
  3. Margins: no ground-truth value sits near a tie or a Kothari cutoff.
  4. Plausible wrong solutions (one mistake each) and a missing report all
     score reward 0 through the real grader.

Run from the repository root:
    uv run --no-project --with nibabel==5.3.2 --with numpy==2.2.5 --with scipy==1.15.2 \
        python tasks/ich-ct-quantification/dev/validate.py
"""

from __future__ import annotations

import json
import math
import sys
import tempfile
from pathlib import Path

import nibabel as nib
import numpy as np
from scipy.spatial import ConvexHull

TASK = Path(__file__).resolve().parents[1]
CASES = TASK / "environment" / "cases"
EXPECTED = TASK / "tests" / "expected.json"
sys.path.insert(0, str(TASK / "solution"))
sys.path.insert(0, str(TASK / "tests"))
import grade  # noqa: E402
import ich_report  # noqa: E402
import make_variants  # noqa: E402

FAILURES: list[str] = []
_GRADING_DIR = tempfile.TemporaryDirectory()
GRADING_CASES = Path(_GRADING_DIR.name)
make_variants.make_variants(CASES, GRADING_CASES)  # examples + hidden registry variants, as in test.sh


def grading_cases() -> list[Path]:
    """Return every grading case folder (the two examples and the hidden registry variants)."""
    return sorted(p for p in GRADING_CASES.iterdir() if p.is_dir())
np.seterr(all="ignore")  # silence spurious matmul warnings from macOS Accelerate


def check(condition: bool, message: str) -> None:
    """Record and print a pass/fail line for one validation check."""
    print(("  PASS  " if condition else "  FAIL  ") + message)
    if not condition:
        FAILURES.append(message)


# ----------------------------------------------------------------------------
# 1. Synthetic images with known answers
# ----------------------------------------------------------------------------
def tilted_affine(pixel: float, spacing: float, tilt_deg: float, flip_x: bool) -> np.ndarray:
    """Return a CT-like affine with square pixels, a given perpendicular slice spacing, and gantry tilt."""
    t = math.radians(tilt_deg)
    a = np.eye(4)
    a[:3, 0] = [-pixel if flip_x else pixel, 0, 0]
    a[:3, 1] = [0, pixel * math.cos(t), pixel * math.sin(t)]
    a[:3, 2] = [0, 0, spacing / math.cos(t)]   # slices stacked along scanner z
    # origin chosen so the grid is centered on world (0, 0, 0) even when the slices are tilted
    a[:3, 3] = [(pixel * 63.5) if flip_x else -(pixel * 63.5), -pixel * 63.5 * math.cos(t),
                -pixel * 63.5 * math.sin(t) - 30.0]
    return a


def write_case(root: Path, name: str, affine: np.ndarray, hu: np.ndarray, mask: np.ndarray) -> Path:
    """Write a synthetic case folder (ct.nii.gz and hematoma_mask.nii.gz) and return its path."""
    d = root / name
    d.mkdir(parents=True)
    nib.save(nib.Nifti1Image(hu.astype(np.int16), affine), d / "ct.nii.gz")
    nib.save(nib.Nifti1Image(mask.astype(np.uint8), affine), d / "hematoma_mask.nii.gz")
    return d


def world_grid(affine: np.ndarray, shape: tuple[int, int, int]) -> np.ndarray:
    """Return the world (RAS mm) coordinates of every voxel center, shape (*shape, 3)."""
    idx = np.stack(np.meshgrid(*[np.arange(n) for n in shape], indexing="ij"), -1).astype(float)
    return idx @ affine[:3, :3].T + affine[:3, 3]


def synthetic_checks() -> None:
    """Check the oracle against closed-form answers on synthetic images."""
    print("1. Synthetic images with known answers")
    shape = (128, 128, 24)
    f32 = 1e-6  # NIfTI stores the affine as float32, so exact geometry holds to ~1e-7 relative
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for tilt, flip in [(0.0, True), (12.5, True), (20.0, False)]:
            aff = tilted_affine(0.5, 1.0, tilt, flip)  # 1 mm slices so voxelization error is small
            shape_e = (128, 128, 60)
            xyz = world_grid(aff, shape_e)
            head = (xyz ** 2).sum(-1) <= 28 ** 2
            # hematoma: ellipsoid centered on the patient's RIGHT (+x in RAS)
            center = np.array([12.0, 4.0, 2.0])
            semi = np.array([9.0, 6.0, 7.0])
            mask = (((xyz - center) / semi) ** 2).sum(-1) <= 1
            hu = np.where(head, 35, -1000) + np.where(mask, 30, 0)
            inside = not (mask[[0, -1]].any() or mask[:, [0, -1]].any() or mask[:, :, [0, -1]].any())
            check(inside, f"tilt {tilt:>4} deg: synthetic ellipsoid lies fully inside the image grid")
            case = write_case(root, f"tilt{tilt}_flip{flip}", aff, hu, mask)
            r = ich_report.measure_case(case)
            _, spacing = ich_report.slice_geometry(aff)
            analytic = 4 / 3 * math.pi * semi.prod() / 1000
            check(math.isclose(spacing, 1.0, rel_tol=f32),
                  f"tilt {tilt:>4} deg: perpendicular slice spacing = 1.000 mm (affine column length {np.linalg.norm(aff[:3, 2]):.3f})")
            check(math.isclose(r["volume_ml"], mask.sum() * 0.5 * 0.5 * 1.0 / 1000, rel_tol=f32),
                  f"tilt {tilt:>4} deg: voxel volume = pixel^2 x perpendicular spacing = 0.25 mm^3")
            check(abs(r["volume_ml"] / analytic - 1) < 0.03,
                  f"tilt {tilt:>4} deg: voxelized ellipsoid {r['volume_ml']:.3f} mL vs analytic {analytic:.3f} mL")
            check(r["side"] == "right", f"tilt {tilt:>4} deg, first axis toward {'L' if flip else 'R'}: side = right")
            err = np.abs(np.array(r["centroid_ras_mm"]) - center).max()
            check(err < 0.25, f"tilt {tilt:>4} deg: centroid recovers the ellipsoid center (max error {err:.3f} mm)")

        # A and B on a rectangle of voxel centers: A = diagonal, B = 2LW / diagonal.
        aff = tilted_affine(0.5, 5.0, 12.5, True)
        mask = np.zeros(shape, bool)
        mask[40:61, 50:61, 12] = True           # 21 x 11 voxels -> L = 10 mm, W = 5 mm between centers
        mask[44:57, 52:59, 11] = True           # smaller neighboring slices
        mask[45:50, 54:56, 13] = True
        hu = np.where(mask, 70, 35)
        r = ich_report.measure_case(write_case(root, "rectangle", aff, hu, mask))
        L, W = 20 * 0.5, 10 * 0.5
        check(math.isclose(r["A_mm"], math.hypot(L, W), rel_tol=f32), f"A = rectangle diagonal = {math.hypot(L, W):.4f} mm")
        check(math.isclose(r["B_mm"], 2 * L * W / math.hypot(L, W), rel_tol=f32),
              f"B = extent perpendicular to the diagonal = {2 * L * W / math.hypot(L, W):.4f} mm")
        areas = {12: 21 * 11, 11: 13 * 7, 13: 5 * 2}  # fractions 1.0, 0.394, 0.043 -> weights 1, 0.5, 0
        check(r["largest_slice_index"] == 12 and math.isclose(r["C_mm"], 1.5 * 5.0, rel_tol=f32),
              f"Kothari C = (1 + 0.5 + 0) x 5 mm = 7.5 mm (areas {areas})")


# ----------------------------------------------------------------------------
# 2. Independent implementation (also used to build the wrong-solution variants)
# ----------------------------------------------------------------------------
def independent_case(case_dir: Path, *, zooms_volume=False, zooms_spacing=False, unweighted_c=False,
                     naive_side=False, edge_inclusive_a=False, axis_aligned_b=False,
                     abc2_in_mm3=False, inverted_ratio=False, one_based_index=False,
                     pixels_not_mm=False, centroid_ignores_shear=False, centroid_flip_x=False,
                     world_x_side=False, mask_equals_one=False, z_sorted_index=False,
                     hardcoded_examples=False, assume_3d=False, header_sform=False) -> dict:
    """Measure one case with different formulas than the oracle; flags inject one mistake each."""
    ct = nib.load(case_dir / "ct.nii.gz")
    m_img = nib.load(case_dir / "hematoma_mask.nii.gz")
    raw_mask = np.asarray(m_img.dataobj)
    if not assume_3d:  # tolerate converters that append a singleton 4th dimension
        raw_mask = raw_mask.reshape(raw_mask.shape[:3]) if raw_mask.ndim > 3 else raw_mask
    mask = (raw_mask == 1) if mask_equals_one else raw_mask.astype(bool)
    aff = m_img.header.get_sform() if header_sform else m_img.affine
    c0, c1, c2 = aff[:3, :3].T
    zooms = np.array(m_img.header.get_zooms()[:3], dtype=float)

    # In-plane orthonormal basis by Gram-Schmidt (instead of a cross-product normal).
    e1 = c0 / np.linalg.norm(c0)
    e2 = c1 - (c1 @ e1) * e1
    e2 /= np.linalg.norm(e2)
    pixel_area = abs((c0 @ e1) * (c1 @ e2))  # parallelogram area spanned by c0, c1 (c0 is parallel to e1)
    triple = abs(c0 @ np.cross(c1, c2))      # parallelepiped volume
    spacing = triple / abs(pixel_area)       # perpendicular slice spacing
    if zooms_spacing:
        spacing = zooms[2]
    voxel = np.prod(zooms) if zooms_volume else triple
    volume = mask.sum() * voxel / 1000

    # Centroid via nibabel's apply_affine (instead of an explicit matrix product).
    centroid = nib.affines.apply_affine(aff, np.argwhere(mask)).mean(axis=0)
    if centroid_ignores_shear:  # indices x header voxel sizes + origin, ignoring off-diagonal terms
        centroid = np.argwhere(mask).mean(axis=0) * np.sign(np.diag(aff[:3, :3])) * zooms + aff[:3, 3]
    if centroid_flip_x:
        centroid = centroid * np.array([-1.0, 1.0, 1.0])

    # Side via the closest canonical (RAS) orientation: increasing first index = patient's Right.
    canon_mask = np.asarray(nib.as_closest_canonical(m_img).dataobj) != 0
    canon_ct = np.asarray(nib.as_closest_canonical(ct).dataobj).astype(float)
    canon_mask = canon_mask.reshape(canon_mask.shape[:3]) if canon_mask.ndim > 3 else canon_mask
    canon_ct = canon_ct.reshape(canon_ct.shape[:3]) if canon_ct.ndim > 3 else canon_ct
    hem_i = np.argwhere(canon_mask)[:, 0].mean()
    head_i = np.argwhere(canon_ct > -200)[:, 0].mean()
    side = "right" if hem_i > head_i else "left"
    if world_x_side:  # assume the world origin is the patient's midline ("x > 0 is right")
        side = "right" if centroid[0] > 0 else "left"
    if naive_side:  # treat the raw array like a displayed image whose low first index is the patient's left
        hem_raw = np.argwhere(mask)[:, 0].mean()
        side = "left" if hem_raw < mask.shape[0] / 2 else "right"

    areas = mask.reshape(-1, mask.shape[2]).sum(0)
    k = int(np.flatnonzero(areas == areas.max())[0])
    ij = np.argwhere(mask[:, :, k]).astype(float)
    world = ij @ np.c_[c0, c1].T                       # in-plane displacement vectors
    uv = np.c_[world @ e1, world @ e2]                 # 2D coordinates in mm
    if pixels_not_mm:
        uv = ij
    hull = uv[ConvexHull(uv).vertices]
    d = np.linalg.norm(hull[:, None] - hull[None], axis=-1)
    p, q = np.unravel_index(np.argmax(d), d.shape)
    a_len = d[p, q] + (np.linalg.norm(c0) if edge_inclusive_a else 0.0)
    a_unit = (hull[q] - hull[p]) / d[p, q]
    perp = np.array([-a_unit[1], a_unit[0]])
    proj = uv @ (np.array([0.0, 1.0]) if axis_aligned_b else perp)
    b_len = proj.max() - proj.min()
    frac = areas / areas.max()
    weights = (areas > 0).astype(float) if unweighted_c else np.select([frac >= 0.75, frac >= 0.25], [1.0, 0.5], 0.0)
    c_len = weights.sum() * spacing
    abc2 = a_len * b_len * c_len / 2 / (1 if abc2_in_mm3 else 1000)
    if z_sorted_index:  # re-sort slices inferior-to-superior and report the index in that order
        slice_z = np.array([(aff @ np.r_[0, 0, kk, 1])[2] for kk in range(mask.shape[2])])
        k = int(np.argsort(np.argsort(slice_z))[k])
    result = {"side": side, "centroid_ras_mm": [float(v) for v in centroid], "volume_ml": volume,
            "largest_slice_index": k + (1 if one_based_index else 0),
            "A_mm": a_len, "B_mm": b_len, "C_mm": c_len, "abc2_ml": abc2,
            "abc2_to_volume_ratio": (volume / abc2) if inverted_ratio else abc2 / volume}
    if hardcoded_examples:  # answers tuned to the two visible cases, reused for everything else
        known = json.loads(EXPECTED.read_text())
        result = known["case_01"] if mask.shape[2] < 40 else known["case_02"]
    return result


def grade_reports(reports: dict | None) -> dict:
    """Write one output file per case (none at all for reports=None) and grade them with tests/grade.py."""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        for case, report in (reports or {}).items():
            (out / f"{case}.json").write_text(json.dumps(report))
        return grade.grade(out, EXPECTED)


def run_cases(flags: dict) -> dict:
    """Run a (possibly wrong) solution on every grading case; a crash leaves that case without output."""
    reports = {}
    for c in grading_cases():
        try:
            reports[c.name] = independent_case(c, **flags)
        except Exception:  # noqa: BLE001 - a crashing script simply produces no output file
            pass
    return reports


def independent_check() -> None:
    """The independent implementation must match the expected report through the real grader."""
    print("2. Independent implementation on all grading cases (examples + hidden registry variants)")
    report = {c.name: independent_case(c) for c in grading_cases()}
    details = grade_reports(report)
    check(details["reward"] == 1, f"independent implementation: {details['fields_correct']}/{details['fields_total']} fields")
    exp = json.loads(EXPECTED.read_text())
    worst = max(abs(report[c][f] / exp[c][f] - 1) for c in exp for f in exp[c] if isinstance(exp[c][f], float))
    worst_mm = max(abs(a - b) for c in exp for a, b in zip(report[c]["centroid_ras_mm"], exp[c]["centroid_ras_mm"]))
    check(worst_mm < 1e-9, f"largest centroid difference from the oracle: {worst_mm:.1e} mm")
    check(worst < 1e-9, f"largest relative difference from the oracle: {worst:.1e}")


# ----------------------------------------------------------------------------
# 3. Margins
# ----------------------------------------------------------------------------
def margins() -> None:
    """Check that no ground-truth value depends on a near-tie or a value at a Kothari cutoff."""
    print("3. Margins around ties and cutoffs")
    for case in sorted(c for c in CASES.iterdir() if c.is_dir()):
        img = nib.load(case / "hematoma_mask.nii.gz")
        mask = np.asarray(img.dataobj) > 0
        areas = mask.sum(axis=(0, 1))
        top2 = np.sort(areas)[-2:]
        frac = areas[areas > 0] / areas.max()
        cutoff_gap = min(np.abs(frac - 0.75).min(), np.abs(frac - 0.25).min())
        k = int(np.argmax(areas))
        ij = np.argwhere(mask[:, :, k])
        pts = np.c_[ij, np.full(len(ij), k)] @ img.affine[:3, :3].T
        d = np.sort(np.linalg.norm(pts[:, None] - pts[None], axis=-1).ravel())[::-1]
        a_gap = d[0] - d[d < d[0] - 1e-12][0]
        check(top2[1] > top2[0], f"{case.name}: largest slice is unique ({top2[1]} vs {top2[0]} voxels)")
        check(cutoff_gap > 0.01, f"{case.name}: every slice is >= {cutoff_gap:.3f} away from the 25%/75% cutoffs")
        check(a_gap > 1e-3, f"{case.name}: longest diameter A is unique (next is {a_gap:.3f} mm shorter)")


# ----------------------------------------------------------------------------
# 4. Wrong solutions must fail
# ----------------------------------------------------------------------------
def wrong_solutions() -> None:
    """Each plausible mistake and a missing report must score reward 0."""
    print("4. Wrong solutions score 0")
    variants = {
        "no report (agent does nothing)": None,
        "voxel volume from header zooms (ignores gantry tilt)": dict(zooms_volume=True),
        "slice spacing from header zooms (ignores gantry tilt)": dict(zooms_spacing=True),
        "C counts every hematoma slice (no Kothari weighting)": dict(unweighted_c=True),
        "side from array position (viewer's left taken as patient's left)": dict(naive_side=True),
        "A measured to voxel edges instead of centers": dict(edge_inclusive_a=True),
        "B along an array axis instead of perpendicular to A": dict(axis_aligned_b=True),
        "ABC/2 left in mm^3": dict(abc2_in_mm3=True),
        "ratio inverted (volume / ABC/2)": dict(inverted_ratio=True),
        "1-based largest slice index": dict(one_based_index=True),
        "A and B in pixels instead of mm": dict(pixels_not_mm=True),
        "centroid from indices x voxel sizes (ignores gantry tilt shear)": dict(centroid_ignores_shear=True),
        "centroid with the x axis sign flipped (LPS/RAS confusion)": dict(centroid_flip_x=True),
        "side from world x sign (assumes the head is centered at x = 0)": dict(world_x_side=True),
        "hematoma voxels taken as mask == 1 (misses other label values)": dict(mask_equals_one=True),
        "largest slice index after re-sorting slices by z": dict(z_sorted_index=True),
        "answers hard-coded from the two example cases": dict(hardcoded_examples=True),
        "assumes 3-D arrays (breaks on a singleton 4th dimension)": dict(assume_3d=True),
        "reads header.get_sform() directly (breaks on qform-only files)": dict(header_sform=True),
    }
    for name, flags in variants.items():
        report = None if flags is None else run_cases(flags)
        details = grade_reports(report)
        wrong = details["fields_total"] - details["fields_correct"]
        check(details["reward"] == 0, f"{name}: reward {details['reward']} ({wrong} wrong fields)")


def main() -> None:
    """Run every validation stage and exit non-zero if any check failed."""
    synthetic_checks()
    independent_check()
    margins()
    wrong_solutions()
    print(f"\n{'ALL CHECKS PASSED' if not FAILURES else f'{len(FAILURES)} CHECK(S) FAILED'}")
    sys.exit(1 if FAILURES else 0)


if __name__ == "__main__":
    main()
