# Hematoma quantification for an ICH registry

Build the hematoma quantification step of an intracerebral hemorrhage (ICH)
registry's imaging pipeline. For every scan, the registry records the
hematoma's side, location, and planimetric volume, together with the bedside
ABC/2 estimate (Kothari et al., 1996) so the two can be compared.

Two example cases are in `/app/cases/`. Each case folder holds a non-contrast
head CT (`ct.nii.gz`) and the radiologists' hematoma segmentation on the same
voxel grid (`hematoma_mask.nii.gz`, where every nonzero voxel is hematoma).
Sources and licenses are in `/app/cases/DATA_SOURCES.md`. Do not modify these
files.

Write `/app/ich_report.py`, run as
`python3 /app/ich_report.py <case_dir> <output_json>`. The registry will run it
on every incoming scan, not just these examples, so it must work for any valid
NIfTI input. It must write one JSON object
with the keys below, in NIfTI world (RAS+) coordinates in millimeters, treating
each voxel as its center:

- `side`: `"left"` or `"right"`, the side of the patient's midline on which the
  hematoma lies (the patient's left or right, not the viewer's).
- `centroid_ras_mm`: the mean position of the hematoma voxels, as `[x, y, z]`.
- `volume_ml`: the hematoma volume in mL.
- `largest_slice_index`: the 0-based index of the slice with the most hematoma
  voxels (slices are indexed by the third array axis).
- `A_mm`: the greatest distance between two hematoma voxels on that slice.
- `B_mm`: the hematoma's width on that slice along the in-plane direction
  perpendicular to A (the range of its voxel positions projected onto that
  direction).
- `C_mm`: the number of hematoma slices, each weighted by its area relative to
  the largest slice (at least 75% counts 1, at least 25% counts 0.5, less
  counts 0), times the distance between adjacent slice planes.
- `abc2_ml`: A × B × C / 2, in mL.
- `abc2_to_volume_ratio`: `abc2_ml` divided by `volume_ml`.

The registry runs the script as an unprivileged user, and it must finish within
2 minutes per scan. A report is correct when
`side` and `largest_slice_index` are exact, each centroid coordinate is within
1 mm, and every other value is within 1% of the reference. The task is solved
only if the script's report is correct for every scan it is run on.
