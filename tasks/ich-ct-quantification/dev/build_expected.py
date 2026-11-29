"""Build tests/expected.json and tests/cases_sha256.txt (development only).

Generates every grading case with tests/make_variants.py, runs the oracle on each,
checks that re-encoded scans reproduce their source scan's physical measurements,
and records SHA-256 checksums of the example files so the verifier can detect
tampering with /app/cases.

Run from the repository root:
    uv run --no-project --with nibabel==5.3.2 --with numpy==2.2.5 \
        python tasks/ich-ct-quantification/dev/build_expected.py
"""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "solution"))
sys.path.insert(0, str(TASK / "tests"))
import ich_report  # noqa: E402
import make_variants  # noqa: E402

np.seterr(all="ignore")  # silence spurious matmul warnings from macOS Accelerate
PHYSICAL = ["volume_ml", "A_mm", "B_mm", "C_mm", "abc2_ml", "abc2_to_volume_ratio"]
SOURCE = {"reg_ras_reversed": "case_01", "reg_uint16_scaled": "case_02",
          "reg_left_offset": "case_01", "reg_left_float": "case_02",
          "reg_qform_only": "case_02", "reg_4d_singleton": "case_01"}
MIRRORED = {"reg_left_offset", "reg_left_float"}


def main() -> None:
    """Generate all grading cases, compute expected results, check invariances, and write outputs."""
    examples = TASK / "environment" / "cases"
    with tempfile.TemporaryDirectory() as tmp:
        names = make_variants.make_variants(examples, Path(tmp))
        expected = {n: ich_report.measure_case(Path(tmp) / n) for n in names}

    ok = True
    for name, src in SOURCE.items():
        e, s = expected[name], expected[src]
        worst = max(abs(e[f] / s[f] - 1) for f in PHYSICAL)
        side_ok = e["side"] == ("left" if name in MIRRORED else s["side"])
        print(f"{name:18s} from {src}: max physical difference {worst:.1e}, side {e['side']:5s} "
              f"({'ok' if side_ok else 'WRONG'}), largest slice {e['largest_slice_index']} vs {s['largest_slice_index']}")
        ok &= worst < 1e-6 and side_ok
    for name, e in expected.items():
        print(f"  {name:18s} side={e['side']:5s} centroid={np.round(e['centroid_ras_mm'], 2).tolist()} "
              f"volume={e['volume_ml']:.4f} abc2={e['abc2_ml']:.4f}")
    if not ok:
        sys.exit("invariance check failed; expected.json not written")

    (TASK / "tests" / "expected.json").write_text(json.dumps(expected, indent=2) + "\n")
    lines = []
    for f in sorted(examples.rglob("*")):
        if f.is_file():
            lines.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  /app/cases/{f.relative_to(examples)}")
    (TASK / "tests" / "cases_sha256.txt").write_text("\n".join(lines) + "\n")
    print(f"wrote tests/expected.json ({len(expected)} cases) and tests/cases_sha256.txt ({len(lines)} files)")


if __name__ == "__main__":
    main()
