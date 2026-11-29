"""Grade the agent's regression tests.

The agent's /app/tests/test_regression.py is copied out of /app and run with
pytest against hidden copies of the library (variants/<name>/marshmallow):

- fixed: the MR's module move and list-index feature, with every other
         behavior restored to marshmallow 4.3.1
- onlyA: fixed plus regression A only (`_get_value_for_key` reads non-Mapping
         objects that support item access by attribute instead of by key)
- onlyB: fixed plus regression B only (`is_collection` rejects iterables that
         are neither sequences nor sets, e.g. generators and dict views)
- onlyE: fixed plus regression E only (`Field.deserialize` resolves a callable
         `load_default` once per field and reuses it, so loads share one
         mutable default and time/uuid defaults go stale)
- onlyF: fixed plus regression F only (`Field.serialize` reads the attribute
         twice, so properties and accessors with side effects run twice)
- onlyH: fixed plus regression H only (with unknown=INCLUDE, `load` pops the
         known keys out of the caller's input to find the unknown ones)
- mr:    the MR as submitted (all five regressions); run for the log only

Reward:
- 0 if any test fails on `fixed` (pytest exit code other than 0);
- otherwise the fraction of regressions caught, where a regression counts as
  caught when the tests ran and at least one failed (pytest exit code 1) on
  the variant that contains only that regression.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

AGENT_TEST = Path("/app/tests/test_regression.py")
VARIANTS = Path("/tests/variants")
REWARD = Path("/logs/verifier/reward.txt")

# Each unintended change in the MR, and the variant that contains only it.
REGRESSIONS = {
    "A (item-access objects read by attribute)": "onlyA",
    "B (is_collection rejects non-sequence iterables)": "onlyB",
    "E (callable load_default resolved once and shared)": "onlyE",
    "F (Field.serialize reads the attribute twice)": "onlyF",
    "H (load with unknown=INCLUDE mutates the caller's input)": "onlyH",
}

# Constructs the instruction forbids: they let a test tell the versions apart
# by reading their source instead of exercising their behavior.
FORBIDDEN = [
    (r"\binspect\b", "the inspect module"),
    (r"\bdis\b", "the dis module"),
    (r"__code__", "__code__"),
    (r"__file__", "__file__"),
    (r"\bopen\s*\(", "open()"),
    (r"\bread_(text|bytes)\b", "read_text/read_bytes"),
    (r"\bsubprocess\b|\bos\.system\b|\bos\.popen\b", "subprocesses"),
    (r"/app\b", "a reference to /app"),
]


def finish(reward: float, message: str) -> None:
    print(message)
    REWARD.write_text(f"{reward}\n")
    sys.exit(0)


def run_pytest(workdir: Path, variant: str) -> int:
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("PYTHON", "PYTEST"))
    }
    env["PYTHONPATH"] = str(VARIANTS / variant)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run(
        [
            sys.executable, "-m", "pytest", "-q",
            "-p", "no:cacheprovider", "-o", "addopts=",
            "test_regression.py",
        ],
        cwd=workdir,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    print(f"----- {variant}: pytest exit code {proc.returncode}")
    print(proc.stdout[-4000:])
    if proc.stderr.strip():
        print(proc.stderr[-2000:])
    return proc.returncode


def main() -> None:
    if not AGENT_TEST.is_file():
        finish(0, f"No test file at {AGENT_TEST}.")

    source = AGENT_TEST.read_text(errors="replace")
    for pattern, name in FORBIDDEN:
        if re.search(pattern, source):
            finish(0, f"Rejected: the test uses {name}, which the instructions forbid.")

    # Run from a scratch directory, so no conftest.py or other file from /app
    # is picked up. run_pytest puts the variant first on PYTHONPATH, so
    # `import marshmallow` loads the code under evaluation even if the agent
    # edited or reinstalled /app.
    workdir = Path(tempfile.mkdtemp(prefix="grade-"))
    shutil.copy(AGENT_TEST, workdir / "test_regression.py")

    run_pytest(workdir, "mr")  # for the log only

    fixed_code = run_pytest(workdir, "fixed")
    if fixed_code != 0:
        finish(
            0,
            f"FAIL: tests must all pass on the corrected MR, got pytest exit code {fixed_code}.",
        )

    caught = []
    for name, variant in REGRESSIONS.items():
        code = run_pytest(workdir, variant)
        if code == 1:
            caught.append(name)
        print(f"regression {name}: {'caught' if code == 1 else 'missed'} (exit code {code})")

    reward = len(caught) / len(REGRESSIONS)
    finish(reward, f"Caught {len(caught)} of {len(REGRESSIONS)} unintended changes: {caught}")


if __name__ == "__main__":
    main()
