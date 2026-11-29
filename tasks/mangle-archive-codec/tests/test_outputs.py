#!/usr/bin/env python3
"""Verifier for the mangle-archive-codec task.

Grading is three equally weighted groups:

  encode  -- byte-identical archives for held-out inputs
  decode  -- exact recovery, and no output file created for rejected archives
  verify  -- accept/reject decision, exit status and diagnostic text

Every expectation was produced by the reference implementation and is stored in
tests/fixtures/, which is mounted only at verification time. The reference
binary itself is deleted before the subject program is ever executed.

Usage: python3 test_outputs.py <path to write reward.json>
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
FIXTURES = TESTS_DIR / "fixtures"
# Every expectation is loaded into memory before the subject is ever executed,
# and the fixture directory is then removed. See load_fixtures().
BLOB: dict[str, bytes] = {}
SUBJECT = Path("/app/mangle")
REFERENCE = Path("/app/ref/mangle")
CASE_TIMEOUT = 60


# --------------------------------------------------------------------- helpers


def note(message: str) -> None:
    print(message, flush=True)


def invoke(args: list[str], cwd: Path):
    """Run the subject program. Returns a CompletedProcess or a failure string."""
    try:
        return subprocess.run(
            [str(SUBJECT), *args],
            cwd=str(cwd),
            capture_output=True,
            timeout=CASE_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return "timed out"
    except OSError as exc:
        return f"could not be executed ({exc.strerror})"


def decode_err(stderr: bytes) -> str:
    return stderr.decode("utf-8", "replace").strip()


class Group:
    def __init__(self, name: str) -> None:
        self.name = name
        self.passed = 0
        self.total = 0

    def record(self, ok: bool, label: str, detail: str = "") -> bool:
        self.total += 1
        if ok:
            self.passed += 1
            note(f"  PASS  {label}")
        else:
            note(f"  FAIL  {label}" + (f" :: {detail}" if detail else ""))
        return ok

    @property
    def fraction(self) -> float:
        return self.passed / self.total if self.total else 0.0


# ----------------------------------------------------------------------- cases


def load_fixtures() -> dict:
    """Read meta.json and every file it references, then delete the directory.

    The subject program runs as a child of this verifier, in the same
    container, so anything left on disk is readable by it. Loading the
    expectations first and removing them afterwards means a subject cannot look
    up the answer it is being asked to produce.
    """
    meta_file = FIXTURES / "meta.json"
    if not meta_file.is_file():
        return {"encode": [], "decode": [], "verify_ok": [], "verify_bad": [],
                "decode_rejects": [], "info": [], "strict_ok": [], "strict_bad": [],
                "usage": []}

    meta = json.loads(meta_file.read_text())
    referenced = set()
    for key in ("encode", "decode", "verify_ok", "verify_bad", "decode_rejects",
                "info", "strict_ok", "strict_bad"):
        for case in meta.get(key, []):
            for field in ("input", "archive", "plain"):
                if field in case:
                    referenced.add(case[field])

    for rel in sorted(referenced):
        path = FIXTURES / rel
        if not path.is_file():
            note(f"  note: fixture {rel} is missing")
            continue
        BLOB[rel] = path.read_bytes()

    shutil.rmtree(FIXTURES, ignore_errors=True)
    if FIXTURES.exists():
        note("  note: could not remove /tests/fixtures (read-only tests directory)")
    return meta


def case_encode(group: Group, tmp: Path, meta: dict, case: dict) -> None:
    label = f"encode {case['name']}"
    expected = BLOB[case["archive"]]

    plain = tmp / "input.bin"
    out = tmp / "out.mng"
    plain.write_bytes(BLOB[case["input"]])
    for stale in (out,):
        stale.unlink(missing_ok=True)

    result = invoke(["encode", str(plain), str(out)], tmp)
    if isinstance(result, str):
        group.record(False, label, result)
        return
    if result.returncode != 0:
        group.record(False, label, f"exit {result.returncode}: {decode_err(result.stderr)[:120]}")
        return
    if not out.is_file():
        group.record(False, label, "no output file written")
        return

    actual = out.read_bytes()
    if actual == expected:
        group.record(True, label)
    elif len(actual) != len(expected):
        group.record(False, label, f"length {len(actual)} != {len(expected)}")
    else:
        diff = next(i for i in range(len(actual)) if actual[i] != expected[i])
        group.record(False, label, f"first differing byte at offset {diff}")


def case_decode(group: Group, tmp: Path, meta: dict, case: dict) -> None:
    label = f"decode {case['name']}"
    expected = BLOB[case["plain"]]

    src = tmp / "input.mng"
    out = tmp / "out.bin"
    src.write_bytes(BLOB[case["archive"]])
    out.unlink(missing_ok=True)

    result = invoke(["decode", str(src), str(out)], tmp)
    if isinstance(result, str):
        group.record(False, label, result)
        return
    if result.returncode != 0:
        group.record(False, label, f"exit {result.returncode}: {decode_err(result.stderr)[:120]}")
        return
    if not out.is_file():
        group.record(False, label, "no output file written")
        return

    actual = out.read_bytes()
    if actual == expected:
        group.record(True, label)
    elif len(actual) != len(expected):
        group.record(False, label, f"length {len(actual)} != {len(expected)}")
    else:
        diff = next(i for i in range(len(actual)) if actual[i] != expected[i])
        group.record(False, label, f"first differing byte at offset {diff}")


def case_reject_decode(group: Group, tmp: Path, meta: dict, case: dict) -> None:
    label = f"decode rejects {case['name']}"
    src = tmp / "bad.mng"
    out = tmp / "should-not-exist.bin"
    src.write_bytes(BLOB[case["archive"]])
    out.unlink(missing_ok=True)

    result = invoke(["decode", str(src), str(out)], tmp)
    if isinstance(result, str):
        group.record(False, label, result)
        return
    if result.returncode != case["exit"]:
        group.record(False, label, f"exit {result.returncode} != {case['exit']}")
        return
    got = decode_err(result.stderr)
    if got != case["stderr"]:
        group.record(False, label, f"stderr {got!r} != {case['stderr']!r}")
        return
    if out.exists():
        group.record(False, label, "created an output file for a rejected archive")
        return
    group.record(True, label)


def case_verify_ok(group: Group, tmp: Path, meta: dict, case: dict) -> None:
    label = f"verify accepts {case['name']}"
    src = tmp / "good.mng"
    src.write_bytes(BLOB[case["archive"]])

    result = invoke(["verify", str(src)], tmp)
    if isinstance(result, str):
        group.record(False, label, result)
        return
    if result.returncode != 0:
        group.record(False, label, f"exit {result.returncode}: {decode_err(result.stderr)[:120]}")
        return
    if result.stdout.strip():
        group.record(False, label, f"printed {result.stdout[:60]!r} on success")
        return
    group.record(True, label)


def case_verify_bad(group: Group, tmp: Path, meta: dict, case: dict) -> None:
    label = f"verify rejects {case['name']}"
    src = tmp / "bad.mng"
    src.write_bytes(BLOB[case["archive"]])

    result = invoke(["verify", str(src)], tmp)
    if isinstance(result, str):
        group.record(False, label, result)
        return
    if result.returncode != case["exit"]:
        group.record(False, label, f"exit {result.returncode} != {case['exit']}")
        return
    got = decode_err(result.stderr)
    if got != case["stderr"]:
        group.record(False, label, f"stderr {got!r} != {case['stderr']!r}")
        return
    group.record(True, label)


def case_info(group: Group, tmp: Path, meta: dict, case: dict) -> None:
    label = f"info {case['name']}"
    src = tmp / "input.mng"
    src.write_bytes(BLOB[case["archive"]])

    result = invoke(["info", str(src)], tmp)
    if isinstance(result, str):
        group.record(False, label, result)
        return
    if result.returncode != 0:
        group.record(False, label, f"exit {result.returncode}: {decode_err(result.stderr)[:120]}")
        return
    got = result.stdout.decode("utf-8", "replace")
    expected = case["stdout"]
    if got == expected:
        group.record(True, label)
    else:
        got_lines, want_lines = got.splitlines(), expected.splitlines()
        for index in range(max(len(got_lines), len(want_lines))):
            have = got_lines[index] if index < len(got_lines) else "<missing>"
            want = want_lines[index] if index < len(want_lines) else "<missing>"
            if have != want:
                group.record(False, label, f"line {index + 1}: {have!r} != {want!r}")
                return
        group.record(False, label, "report differs")


def case_verify_strict(group: Group, tmp: Path, meta: dict, case: dict) -> None:
    label = f"verify --strict rejects {case['name']}"
    src = tmp / "input.mng"
    src.write_bytes(BLOB[case["archive"]])

    result = invoke(["verify", "--strict", str(src)], tmp)
    if isinstance(result, str):
        group.record(False, label, result)
        return
    if result.returncode != case["exit"]:
        group.record(False, label, f"exit {result.returncode} != {case['exit']}")
        return
    got = decode_err(result.stderr)
    if got != case["stderr"]:
        group.record(False, label, f"stderr {got!r} != {case['stderr']!r}")
        return
    group.record(True, label)


def case_verify_strict_ok(group: Group, tmp: Path, meta: dict, case: dict) -> None:
    label = f"verify --strict accepts {case['name']}"
    src = tmp / "input.mng"
    src.write_bytes(BLOB[case["archive"]])

    result = invoke(["verify", "--strict", str(src)], tmp)
    if isinstance(result, str):
        group.record(False, label, result)
        return
    if result.returncode != 0:
        group.record(False, label, f"exit {result.returncode}: {decode_err(result.stderr)[:120]}")
        return
    group.record(True, label)


def case_usage(group: Group, tmp: Path, meta: dict, case: dict) -> None:
    label = "usage error"
    result = invoke(["frobnicate"], tmp)
    if isinstance(result, str):
        group.record(False, label, result)
        return
    if result.returncode != 1:
        group.record(False, label, f"exit {result.returncode} != 1")
        return
    expected = " ".join(case["stderr"].split())
    got = " ".join(result.stderr.decode("utf-8", "replace").split())
    if got != expected:
        group.record(False, label, f"stderr {got!r} != {expected!r}")
        return
    group.record(True, label)


# ------------------------------------------------------------------------ main


def main() -> int:
    reward_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/logs/verifier/reward.txt")
    reward_path.parent.mkdir(parents=True, exist_ok=True)

    groups = {
        "encode": Group("encode"),
        "decode": Group("decode"),
        "verify": Group("verify"),
        "info": Group("info"),
        "strict": Group("strict"),
    }
    notes: list[str] = []

    # Belt and braces: test.sh already does this.
    if REFERENCE.exists():
        shutil.rmtree(REFERENCE, ignore_errors=True)
        notes.append("removed /app/ref before grading")

    meta = load_fixtures()

    subject_ok = SUBJECT.is_file()
    if subject_ok:
        try:
            os.chmod(SUBJECT, 0o755)
        except OSError as exc:
            notes.append(f"could not set the executable bit: {exc.strerror}")

    note("== subject ==")
    if not subject_ok:
        note(f"  FAIL  /app/mangle missing or not a regular file")
    else:
        note(f"  found {SUBJECT} ({SUBJECT.stat().st_size} bytes)")

    if subject_ok:
        runners = {
            "encode": case_encode,
            "decode": case_decode,
            "verify_ok": case_verify_ok,
            "verify_bad": case_verify_bad,
            "decode_rejects": case_reject_decode,
            "info": case_info,
            "strict_ok": case_verify_strict_ok,
            "strict_bad": case_verify_strict,
        }
        for key, runner in runners.items():
            if not meta.get(key):
                continue
            if key == "encode":
                group = groups["encode"]
            elif key == "decode":
                group = groups["decode"]
            elif key == "info":
                group = groups["info"]
            elif key in ("strict_ok", "strict_bad"):
                group = groups["strict"]
            else:
                group = groups["verify"]
            note(f"== {key} ==")
            with tempfile.TemporaryDirectory() as tmp_name:
                tmp = Path(tmp_name)
                for case in meta[key]:
                    runner(group, tmp, meta, case)
        for case in meta.get("usage", []):
            note("== usage ==")
            with tempfile.TemporaryDirectory() as tmp_name:
                case_usage(groups["verify"], Path(tmp_name), meta, case)

    scored = [g for g in groups.values() if g.total]
    reward = sum(g.fraction for g in scored) / len(scored) if scored else 0.0
    reward = max(0.0, min(1.0, round(reward, 3)))

    note("== summary ==")
    for group in groups.values():
        if group.total:
            note(f"  {group.name:<7} {group.passed}/{group.total} = {group.fraction:.3f}")
        else:
            note(f"  {group.name:<7} not scored (0.000)")
    for message in notes:
        note(f"  note: {message}")
    note(f"  reward  {reward:.3f}")

    reward_path.write_text(f"{reward:.3f}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
