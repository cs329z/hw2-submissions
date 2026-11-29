# Development notes (not part of the Harbor task)

Nothing in this folder is copied into the task container.

## Task design

The agent writes `/app/ich_report.py`, a per-scan pipeline step that computes the
hematoma side, centroid, planimetric volume, and Kothari ABC/2 from a head CT and
its radiologist segmentation. The verifier runs that script on the two example
scans and on six hidden registry scans, and reports which scans and fields are
wrong (the reward is 1 only if every scan is correct).

## Data

`environment/cases/` holds two real non-contrast head CTs with radiologist
hematoma masks (see `environment/cases/DATA_SOURCES.md`):

| Case | Source | Geometry |
|---|---|---|
| `case_01` | CQ500-CT-236, right putaminal hemorrhage | 512 x 512 x 32, 0.488 mm pixels, 5.0 mm slices, 12.5 degree gantry tilt (sheared affine) |
| `case_02` | CQ500-CT-247, right mesial temporal hemorrhage | 512 x 512 x 51, 0.488 mm pixels, 3.0 mm slices, no tilt |

The CT files are the Seg-CQ500 `CT.nii` files gzipped byte-for-byte; the masks
are the Seg-CQ500 `ICH_mask.nii.gz` files unchanged.

The hidden registry scans are built at grading time by `tests/make_variants.py`
from those same two scans. They re-encode the data the way other scanners and
DICOM-to-NIfTI converters store it:

| Hidden scan | From | Re-encoding |
|---|---|---|
| `reg_ras_reversed` | case_01 | first axis toward patient Right, slices stored superior-to-inferior |
| `reg_uint16_scaled` | case_02 | CT as uint16 with scl_slope=1, scl_inter=-1024; mask stored as 255 |
| `reg_left_offset` | case_01 | mirrored left-right (left-sided hemorrhage), patient 40 mm off the world x origin |
| `reg_left_float` | case_02 | mirrored left-right, first axis toward Right, float32 CT and mask, 30 mm off x |
| `reg_qform_only` | case_02 | geometry stored only in the qform (qform_code=1, sform_code=0) |
| `reg_4d_singleton` | case_01 | stored with a trailing singleton 4th dimension, shape 512 x 512 x 32 x 1 |

Every re-encoding except mirroring preserves all physical measurements exactly
(only the slice index changes when slices are reversed). The mirrored scans are
left-sided hemorrhages whose centroid x is still positive, so assuming the world
origin is the midline gives the wrong side.

Why this design (development history, all pilot runs kept outside the repo):

| Version | Change | Pilot result (Gemini 3.8 Flash) |
|---|---|---|
| v1 | two scans, answers written to one JSON file | 1/1 passed in about 2 minutes |
| v2 | reusable script graded on four hidden scans, instruction listed every way the hidden scans differ | 1 pass, 1 fail (side wrong on both off-center left-sided scans), 1 cancelled |
| v3 | same verifier and hidden scans, instruction rewritten in the Terminal-Bench Science style (goal, inputs, deliverable, output definitions, tolerances) without listing how registry scans differ | 1 fail (side wrong on both off-center left-sided scans), 1 cancelled, 1 agent-setup timeout |
| v4 | two more hidden scans (qform-only geometry, singleton 4th dimension), per-scan grading report, an explicit robustness requirement in the instruction (the script must work for any valid NIfTI input), and agent-install packages cached in the image | 0/5 passed (all five wrong side on both off-center left-sided scans, four of five also crashed on the 4-D scan, every other field correct) |
| v5 (submitted) | instruction drops the unenforced library limit and states that the script runs as an unprivileged user, verifier gives that user a writable /app and home | 0/5 passed (four took the side from the sign of world x, one inverted the axis convention, four of five also crashed on the 4-D scan, every geometry field correct) |

The v1 pilot's code assumed `mask == 1` and "x > 0 is the patient's right",
both of which hold for the example scans but not for scans from other
converters or patients. The v2 failure shows the same assumption surviving even
when the instruction warned that the head need not be at the world origin. The
v4 instruction states every graded quantity and tolerance, and says that the script
must work for any valid NIfTI input. It does not list the specific encodings or positions, so
working out what that requires is left to the agent, as Terminal-Bench tasks do (for example, model-extraction-relu-logits does not say that the verifier
swaps in a different network).

Why the radiologist mask is provided instead of asking the agent to segment:
mini-SWE-agent returns only text to the model (its `multimodal_regex` is empty in
this assignment's configuration), so the agent cannot view images. On these real
scans, reasonable HU-threshold pipelines missed the radiologist volume by 100 to
200 percent, so a segmentation requirement would not be fairly gradable.

## Verifier hardening (`tests/test.sh`)

The verifier runs the agent's code, so it:
- checks the example files against `tests/cases_sha256.txt` (reward 0 if modified),
- moves `expected.json` into a root-only directory and deletes it from `/tests`
  before any agent code runs,
- runs `/app/ich_report.py` as the unprivileged user `nobody` (stated in the
  instruction), 120 s per scan, from `/app` with a writable home directory, after giving
  that user write access to `/app` so scratch files do not break a correct script,
- deletes `reward.txt` and `reward.json` from `/logs/verifier` before and after
  the agent's code runs (the folder is writable during the agent's turn), and
- grades with `python3 -I -S` (standard library only, no site hooks).

Tested in the container (arm64 and amd64 builds from a clean export of the commit):

| Scenario | Reward |
|---|---|
| oracle | 1 |
| no script | 0 |
| planted `reward.json` | 0 |
| modified `/app/cases` | 0 |
| script that reads `/tests/expected.json` (PermissionError) | 0 |
| script that writes `reward.txt = 1` | 0 |
| the pilot's "x > 0 is right" rule | 0 |
| correct script that writes scratch files in `/app`, the working directory, and home | 1 |
| correct script that imports a package installed system-wide | 1 |

## Expected values

    uv run --no-project --with nibabel==5.3.2 --with numpy==2.2.5 \
        python tasks/ich-ct-quantification/dev/build_expected.py

builds every grading case with `tests/make_variants.py`, runs the oracle on each,
checks that re-encoded scans reproduce their source scan's measurements (and
that mirrored scans are left-sided), and writes `tests/expected.json` and
`tests/cases_sha256.txt`.

## Validation

    uv run --no-project --with nibabel==5.3.2 --with numpy==2.2.5 --with scipy==1.15.2 \
        python tasks/ich-ct-quantification/dev/validate.py

Checks: closed-form synthetic cases (gantry tilt, orientation, A/B/C, centroid),
an independent implementation that matches the oracle on all eight grading cases
(to 1e-15), margins around ties and Kothari cutoffs, a missing report, and 18
plausible wrong solutions (including the pilot's `mask == 1` and "x > 0 is
right" assumptions, re-sorting slices, hard-coding the example answers, assuming 3-D arrays, and
reading the sform directly). The missing report and every wrong solution score
0 through the real grader.

`dev/check_midline_methods.py` checks that the graded side does not depend on how a
solution finds the patient's midline. The head centroid (the oracle's method), the bone
centroid, the soft-tissue centroid, and the midpoint of the head's width all give the
expected side on every grading scan, with at least 16.9 mm to spare.
