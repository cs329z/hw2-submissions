"""Verifier for scan-to-cad-bracket.

Five checks, reward = fraction passed (written to /logs/verifier/reward.txt):
  1. params      every value in /app/params.json within +-0.05 mm of the truth
  2. nominal     agent's make_bracket.py on the TRUE params matches the reference
  3-5. variants  same geometric check on three hidden parameter sets

A geometric check passes when the agent's STEP output is one valid solid with
at most MAX_FACES faces and its symmetric-difference volume against the
reference solid (built by reference_bracket.py from the same params) is at most
MAX_SYMDIFF mm^3. Details for every check go to /logs/verifier/details.json.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import FreeCAD  # noqa: E402,F401  (must be imported before Part, or Part segfaults)
import Part  # noqa: E402

import reference_bracket as rb  # noqa: E402

APP = Path("/app")
LOGS = Path("/logs/verifier")
PARAM_TOL = 0.05
MAX_FACES = 80
MAX_SYMDIFF = 1.0
RUN_TIMEOUT = 120


def check_params(truth: dict) -> dict:
    path = APP / "params.json"
    if not path.is_file():
        return {"passed": False, "reason": "/app/params.json not found"}
    try:
        got = json.loads(path.read_text())
    except ValueError as exc:
        return {"passed": False, "reason": f"params.json is not valid JSON: {exc}"}
    if not isinstance(got, dict):
        return {"passed": False, "reason": "params.json is not a JSON object"}
    errors, missing = {}, [k for k in truth if k not in got]
    for key, true_value in truth.items():
        if key in got:
            try:
                errors[key] = round(abs(float(got[key]) - true_value), 4)
            except (TypeError, ValueError):
                errors[key] = None
    bad = {k: e for k, e in errors.items() if e is None or e > PARAM_TOL}
    return {
        "passed": not missing and not bad,
        "missing": missing,
        "out_of_tolerance": bad,
        "abs_errors": errors,
    }


def symmetric_difference(a: Part.Shape, b: Part.Shape) -> float:
    try:
        return a.cut(b).Volume + b.cut(a).Volume
    except Exception:  # fall back to the fuse identity if a cut fails
        return 2 * a.fuse(b).Volume - a.Volume - b.Volume


def check_geometry(name: str, params: dict, workdir: Path) -> dict:
    script = APP / "make_bracket.py"
    if not script.is_file():
        return {"passed": False, "reason": "/app/make_bracket.py not found"}
    params_path = workdir / f"{name}.json"
    out_path = workdir / f"{name}.step"
    params_path.write_text(json.dumps(params))
    try:
        proc = subprocess.run(
            ["python3", str(script), str(params_path), str(out_path)],
            cwd=workdir,
            capture_output=True,
            text=True,
            timeout=RUN_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return {"passed": False, "reason": f"make_bracket.py exceeded {RUN_TIMEOUT}s"}
    result = {"returncode": proc.returncode, "stderr_tail": proc.stderr[-1500:]}
    if not out_path.is_file():
        return {**result, "passed": False, "reason": "no STEP file was written"}

    shape = Part.Shape()
    try:
        shape.read(str(out_path))
    except Exception as exc:
        return {**result, "passed": False, "reason": f"could not read STEP: {exc}"}
    solids = shape.Solids
    result.update(n_solids=len(solids), n_faces=len(shape.Faces))
    if len(solids) != 1:
        return {**result, "passed": False, "reason": f"expected 1 solid, found {len(solids)}"}
    solid = solids[0]
    if not solid.isValid():
        return {**result, "passed": False, "reason": "solid is not valid"}
    if len(solid.Faces) > MAX_FACES:
        return {**result, "passed": False, "reason": f"{len(solid.Faces)} faces > {MAX_FACES}"}

    reference = rb.build(params)
    sym = symmetric_difference(solid, reference)
    result.update(volume=round(solid.Volume, 3), reference_volume=round(reference.Volume, 3),
                  symmetric_difference=round(sym, 4))
    result["passed"] = sym <= MAX_SYMDIFF
    if not result["passed"]:
        result["reason"] = f"symmetric difference {sym:.3f} mm^3 > {MAX_SYMDIFF}"
    return result


def main() -> float:
    truth = json.loads((HERE / "true_params.json").read_text())
    variants = json.loads((HERE / "variants.json").read_text())
    details: dict[str, dict] = {"params": check_params(truth)}
    with tempfile.TemporaryDirectory() as tmp:
        workdir = Path(tmp)
        details["nominal"] = check_geometry("nominal", truth, workdir)
        for name, overrides in variants.items():
            details[f"variant:{name}"] = check_geometry(name, {**truth, **overrides}, workdir)
    passed = sum(bool(d.get("passed")) for d in details.values())
    reward = passed / len(details)
    os.makedirs(LOGS, exist_ok=True)
    with open(LOGS / "details.json", "w") as fh:
        json.dump(details, fh, indent=2)
    for name, d in details.items():
        print(f"{'PASS' if d.get('passed') else 'FAIL'}  {name:28s} {d.get('reason', '')}")
    print(f"reward = {passed}/{len(details)} = {reward:.2f}")
    return reward


if __name__ == "__main__":
    try:
        reward = main()
    except Exception:
        traceback.print_exc()
        reward = 0.0
    # Plain os/open calls (no pathlib) so the reward is always written; then
    # exit immediately, skipping FreeCAD's C++ teardown.
    os.makedirs("/logs/verifier", exist_ok=True)
    with open("/logs/verifier/reward.txt", "w") as fh:
        fh.write(f"{reward}\n")
    sys.stdout.flush()
    os._exit(0)
