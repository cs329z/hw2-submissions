"""Run submissions on fresh proxy projects and check the recovered cuts."""

import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory

from fixtures import PROFILES, define, render

UID = 65534


def launch(candidate, project, output):
    user = {"user": UID, "group": UID, "extra_groups": []} if os.geteuid() == 0 else {}
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C", "HOME": str(output.parent)}
    with subprocess.Popen(
        [sys.executable, "-I", str(candidate), str(project), str(output)],
        cwd=output.parent, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, start_new_session=True, **user,
    ) as child:
        try:
            log, _ = child.communicate(timeout=25)
        finally:
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        if child.returncode:
            lines = log.decode(errors="replace").strip().splitlines()
            raise ValueError(f"recover.py exited {child.returncode}: "
                             f"{lines[-1][:240] if lines else 'no diagnostic'}")


def compare(output, expected):
    info = output.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > 256 * 1024:
        raise ValueError("Expected a regular JSON edit list")
    doc = json.loads(output.read_text())
    actual = doc.get("clips") if isinstance(doc, dict) else None
    if not isinstance(actual, list):
        raise ValueError("Expected a clips array")
    if len(actual) != len(expected):
        raise ValueError(f"Expected {len(expected)} clips, got {len(actual)}")
    for index, (actual_clip, expected_clip) in enumerate(zip(actual, expected), 1):
        if (not isinstance(actual_clip, dict) or not isinstance(actual_clip.get("source"), str)
                or type(actual_clip.get("in_ms")) is not int
                or type(actual_clip.get("out_ms")) is not int):
            raise ValueError(f"Cut {index}: expected source, integer in_ms and integer out_ms")
        fields = {key: actual_clip[key] for key in expected_clip}
        if fields != expected_clip:
            raise ValueError(f"Cut {index}: expected {expected_clip}, got {fields}")


def verify(candidate, cases):
    passed = 0
    with TemporaryDirectory(prefix="edit-check-") as folder:
        root = Path(folder)
        root.chmod(0o755)
        script = root / "recover.py"
        shutil.copyfile(candidate, script)
        for name in cases:
            source_dir = root / name / "input"
            target_dir = root / name / "output"
            target_dir.mkdir(parents=True)
            if os.geteuid() == 0:
                os.chown(target_dir, UID, UID)
            fixture = define(PROFILES[name])
            render(fixture, source_dir)
            output = target_dir / "recovered.json"
            try:
                launch(script, source_dir, output)
                compare(output, fixture.expected_clips())
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                print(f"FAIL {name}: {error}", flush=True)
            else:
                passed += 1
                print(f"PASS {name}: recovered {len(fixture.cuts)} cuts exactly", flush=True)

    print(f"Correctness scenarios: {passed}/{len(cases)}", flush=True)
    return passed == len(cases)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--case", action="append", choices=PROFILES)
    args = parser.parse_args()
    if (not args.candidate.is_file() or args.candidate.is_symlink()
            or args.candidate.stat().st_size > 512 * 1024):
        parser.error("Expected a regular recover.py source file")
    cases = args.case or list(PROFILES)
    return 0 if verify(args.candidate, cases) else 1


if __name__ == "__main__":
    sys.exit(main())
