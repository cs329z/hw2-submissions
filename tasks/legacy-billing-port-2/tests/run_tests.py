"""Verifier for legacy-billing-port.

Feeds the hidden records in cases.csv to /app/billcalc.py and compares every
output line, byte for byte, with what the legacy binary printed (expected.txt).
Exits 0 only if every record matches. Prints a breakdown for the logs.
"""

import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

TESTS = Path(__file__).resolve().parent
CANDIDATE = Path("/app/billcalc.py")
BATCH = 100
BATCH_TIMEOUT_SEC = 30


def run_batch(script: Path, workdir: Path, records: list[str]) -> list[str]:
    try:
        proc = subprocess.run(
            [sys.executable, "-I", str(TESTS / "sandbox_runner.py"), str(script)],
            input="\n".join(records) + "\n",
            capture_output=True,
            text=True,
            timeout=BATCH_TIMEOUT_SEC,
            cwd=workdir,
        )
    except subprocess.TimeoutExpired:
        return ["<timeout>"]
    if proc.returncode != 0:
        tail = proc.stderr.strip().splitlines()[-1:] or ["<no stderr>"]
        print(f"  batch exited with code {proc.returncode}: {tail[0]}")
    return proc.stdout.splitlines()


def differing_fields(expected: str, actual: str) -> list[str]:
    exp, act = expected.split(), actual.split()
    if len(exp) != len(act):
        return ["<shape>"]
    names = ["account"] + [token.split("=")[0] for token in exp[1:]]
    return [name for name, e, a in zip(names, exp, act) if e != a]


def main() -> int:
    records = (TESTS / "cases.csv").read_text().splitlines()
    expected = (TESTS / "expected.txt").read_text().splitlines()
    assert len(records) == len(expected)

    if not CANDIDATE.is_file():
        print(f"FAIL: {CANDIDATE} does not exist")
        return 1

    passed = 0
    field_misses: Counter[str] = Counter()
    examples: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        # Run a private copy from an empty directory: the port must be one file.
        script = Path(tmp) / "billcalc.py"
        shutil.copyfile(CANDIDATE, script)
        for start in range(0, len(records), BATCH):
            batch = records[start : start + BATCH]
            output = run_batch(script, Path(tmp), batch)
            for offset, record in enumerate(batch):
                want = expected[start + offset]
                got = output[offset] if offset < len(output) else "<missing>"
                if got == want:
                    passed += 1
                    continue
                field_misses.update(differing_fields(want, got))
                if len(examples) < 10:
                    examples.append(f"  input:    {record}\n  expected: {want}\n  actual:   {got}")

    total = len(records)
    print(f"records matched: {passed}/{total} ({passed / total:.2%})")
    if field_misses:
        print("mismatches by field: " + ", ".join(f"{k}={v}" for k, v in field_misses.most_common()))
        print("first mismatches:")
        print("\n\n".join(examples))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
