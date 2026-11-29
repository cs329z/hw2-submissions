"""Build the registry scans used for grading (Python standard library + numpy + nibabel).

The two example cases are real CQ500 head CTs with Seg-CQ500 radiologist masks.
The hidden registry scans are re-encodings of those same scans that mimic how
different scanners and DICOM-to-NIfTI converters store data:

  reg_ras_reversed   case_01 stored with the first axis toward patient Right and
                     the slices in reverse (superior-to-inferior) order.
  reg_uint16_scaled  case_02 with the CT stored as uint16 plus NIfTI scaling
                     (scl_slope=1, scl_inter=-1024) and the mask stored as 255.
  reg_left_offset    case_01 mirrored left-right (a left-sided hemorrhage) with
                     the patient positioned 40 mm off the world x origin.
  reg_left_float     case_02 mirrored left-right, stored with the first axis toward
                     patient Right, float32 CT and mask, positioned 30 mm off x.
  reg_qform_only     case_02 with its geometry stored only in the NIfTI qform
                     (qform_code=1, sform_code=0), as some converters write it.
  reg_4d_singleton   case_01 stored with a trailing singleton 4th dimension,
                     shape (512, 512, 32, 1), as some converters write single volumes.

Re-orientation, slice reversal, data-type changes, header geometry fields, extra
singleton dimensions, and origin shifts change only
how the scan is stored, so every physical measurement except the slice index is
unchanged. Mirroring creates an anatomically plausible left-sided hemorrhage from
the same real data. The slices are always indexed by the third array axis.

Usage:
    python3 make_variants.py <example_cases_dir> <output_cases_dir>
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import nibabel as nib
import numpy as np

CT, MASK = "ct.nii.gz", "hematoma_mask.nii.gz"


def load_pair(case_dir: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (CT in HU as float32, binary mask as uint8, affine) for one example case."""
    ct = nib.load(case_dir / CT)
    mask = nib.load(case_dir / MASK)
    return ct.get_fdata(dtype=np.float32), (np.asarray(mask.dataobj) != 0).astype(np.uint8), ct.affine.copy()


def flip_axes(data: np.ndarray, affine: np.ndarray, axes: tuple[int, ...]) -> tuple[np.ndarray, np.ndarray]:
    """Reverse the storage order along the given array axes without moving any voxel in world space."""
    flipped = data
    index_map = np.eye(4)
    for ax in axes:
        flipped = np.flip(flipped, axis=ax)
        index_map[ax, ax] = -1
        index_map[ax, 3] = data.shape[ax] - 1
    return np.ascontiguousarray(flipped), affine @ index_map


def mirror_left_right(data: np.ndarray) -> np.ndarray:
    """Mirror the anatomy across the first array axis while keeping the affine (left and right swap)."""
    return np.ascontiguousarray(np.flip(data, axis=0))


def shift_origin(affine: np.ndarray, dx_mm: float) -> np.ndarray:
    """Return the affine with the world x coordinate of every voxel shifted by dx_mm."""
    shifted = affine.copy()
    shifted[0, 3] += dx_mm
    return shifted


def save(out_dir: Path, ct: np.ndarray, mask: np.ndarray, affine: np.ndarray, *,
         ct_dtype=np.int16, ct_scale: tuple[float, float] | None = None,
         mask_dtype=np.uint8, mask_value: float = 1, geometry: str = "sform",
         singleton_4d: bool = False) -> None:
    """Write ct.nii.gz and hematoma_mask.nii.gz with the requested storage encoding.

    geometry="sform" stores the affine in the sform only (code 2); geometry="qform"
    stores it in the qform only (code 1, sform zeroed with code 0), which can only
    represent affines without shear. singleton_4d appends a size-1 fourth dimension.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    if ct_scale is None:
        stored = ct.astype(ct_dtype)
    else:
        slope, inter = ct_scale
        stored = np.rint((ct - inter) / slope).astype(ct_dtype)
    mask_stored = (mask * mask_value).astype(mask_dtype)
    if singleton_4d:
        stored, mask_stored = stored[..., np.newaxis], mask_stored[..., np.newaxis]
    ct_img = nib.Nifti1Image(stored, affine)
    if ct_scale is not None:
        ct_img.header.set_slope_inter(*ct_scale)
    mask_img = nib.Nifti1Image(mask_stored, affine)
    for img in (ct_img, mask_img):
        if geometry == "qform":
            img.set_qform(affine, code=1, strip_shears=False)
            img.set_sform(np.zeros((4, 4)), code=0)
        else:
            img.set_sform(affine, code=2)
            img.set_qform(None, code=0)
    nib.save(ct_img, out_dir / CT)
    nib.save(mask_img, out_dir / MASK)


def make_variants(examples: Path, out: Path) -> list[str]:
    """Copy the example cases and write the hidden registry variants; return all case names."""
    for name in ("case_01", "case_02"):
        shutil.copytree(examples / name, out / name, dirs_exist_ok=True)
    ct1, m1, a1 = load_pair(examples / "case_01")
    ct2, m2, a2 = load_pair(examples / "case_02")

    ct, aff = flip_axes(ct1, a1, (0, 2))
    m, _ = flip_axes(m1, a1, (0, 2))
    save(out / "reg_ras_reversed", ct, m, aff)

    save(out / "reg_uint16_scaled", ct2, m2, a2, ct_dtype=np.uint16, ct_scale=(1.0, -1024.0), mask_value=255)

    save(out / "reg_left_offset", mirror_left_right(ct1), mirror_left_right(m1), shift_origin(a1, 40.0))

    ct, aff = flip_axes(mirror_left_right(ct2), a2, (0,))
    m, _ = flip_axes(mirror_left_right(m2), a2, (0,))
    save(out / "reg_left_float", ct, m, shift_origin(aff, 30.0), ct_dtype=np.float32, mask_dtype=np.float32)

    save(out / "reg_qform_only", ct2, m2, a2, geometry="qform")

    save(out / "reg_4d_singleton", ct1, m1, a1, singleton_4d=True)

    return sorted(p.name for p in out.iterdir() if p.is_dir())


if __name__ == "__main__":
    print("\n".join(make_variants(Path(sys.argv[1]), Path(sys.argv[2]))))
