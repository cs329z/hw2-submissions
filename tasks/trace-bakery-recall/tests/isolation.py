"""Run the submitted program on one incident without granting access to grading files."""

import json
import os
from pathlib import Path
import pwd
import shutil
import signal
import stat
import subprocess
import sys
import tempfile


def _container_root():
    return sys.platform == "linux" and os.geteuid() == 0


def lock_verifier_sources(tests_dir: Path):
    # Local development callers run trusted implementations with the host user.
    if _container_root():
        tests_dir.chmod(0o700)


def run_program(app_dir: Path, incident_dir: Path, timeout_seconds: int) -> dict:
    with tempfile.TemporaryDirectory(prefix="bakery-run-") as tmp:
        root = Path(tmp)
        work = root / "app"
        inputs = root / "incident"
        results = root / "out"
        # Preserve any modules, packages and data the agent installed in /app.
        # Copy symlinks as links. Do not follow links supplied by the entrant as root.
        shutil.copytree(app_dir, work, symlinks=True)
        shutil.copytree(incident_dir, inputs)
        results.mkdir()
        credentials = {}
        if _container_root():
            user = pwd.getpwnam("nobody")
            credentials = {"user": user.pw_uid, "group": user.pw_gid, "extra_groups": []}
            root.chmod(0o711)
            for path in [work, *work.rglob("*"), results]:
                os.chown(path, user.pw_uid, user.pw_gid, follow_symlinks=False)
            for path in [inputs, *inputs.rglob("*")]:
                path.chmod(0o555 if path.is_dir() else 0o444)

        output = results / "answer.json"
        env = {"PATH": os.environ.get("PATH", os.defpath), "HOME": str(work),
               "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"}
        command = [sys.executable, str(work / "recall.py"), str(inputs), str(output)]
        with tempfile.TemporaryFile() as errors:
            child = subprocess.Popen(command, cwd=work, env=env, stdout=subprocess.DEVNULL,
                                     stderr=errors, start_new_session=True, **credentials)
            try:
                code = child.wait(timeout=timeout_seconds)
            finally:
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                child.wait()
            if code:
                errors.seek(0, os.SEEK_END)
                errors.seek(max(0, errors.tell() - 1600))
                detail = errors.read().decode("utf-8", errors="replace")
                raise ValueError(f"Submitted program exited with code {code}: {detail}")
        descriptor = os.open(output, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(descriptor, encoding="utf-8") as result:
            if not stat.S_ISREG(os.fstat(result.fileno()).st_mode):
                raise ValueError("Expected a regular JSON output file")
            value = json.load(result)
        if not isinstance(value, dict):
            raise ValueError("The submitted output must be a JSON object")
        return value
