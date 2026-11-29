"""Verifier for the legacy Fortran port task.

1. Build the reference program from /tests/gagred.f with the documented flags
   (inside the verifier, so the expected reports never exist in the agent's
   environment and always come from the platform the task runs on).
2. Generate the fixed suite of hidden card decks (tests/decks.py) and run the
   reference program on each of them.
3. Run the agent's /app/port.py on every deck as an unprivileged user, with
   process creation (audit hook and a kernel process limit), ctypes, native
   code from outside the standard library and numpy, and third-party imports
   disabled, and compare its standard output with the reference report byte
   for byte.

The reward is 1 if every report is identical, otherwise 0.  Per-deck results
are written to /logs/verifier/metrics.json.
"""

import collections
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from decks import hidden_decks  # noqa: E402

PORT_SCRIPT = os.environ.get("PORT_SCRIPT", "/app/port.py")
LOG_DIR = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
TESTS_DIR = Path(__file__).resolve().parent
FFLAGS = ["-std=legacy", "-O0", "-ffp-contract=off", "-fwrapv", "-w"]
TIME_LIMIT_SEC = 20
NOBODY_UID = 65534
NOBODY_GID = 65534

# Runs the port inside one Python process that cannot start other programs,
# load native code through ctypes, or import anything but the standard
# library and numpy.
RUNNER = r'''
import os, resource, runpy, sys
import numpy  # loaded before the restrictions below take effect

_ALLOWED = set(sys.stdlib_module_names) | {"numpy"}
_BLOCKED_EVENTS = {"subprocess.Popen", "os.system", "os.exec", "os.posix_spawn",
                   "os.spawn", "os.fork", "os.forkpty", "pty.spawn"}
# Extension modules may only come from the standard library and numpy.
_NATIVE_DIRS = tuple(os.path.realpath(d) + os.sep for d in (
    os.path.join(os.path.dirname(os.__file__), "lib-dynload"),
    os.path.dirname(numpy.__file__)))


class _OnlyStdlibAndNumpy:
    @staticmethod
    def find_spec(name, path=None, target=None):
        # _sysconfigdata_* is the platform's part of the standard library.
        if (name.partition(".")[0] not in _ALLOWED and name != "__main__"
                and not name.startswith("_sysconfigdata")):
            raise ImportError("only the standard library and numpy can be imported: " + name)
        return None


def _audit(event, args):
    if event in _BLOCKED_EVENTS or event.startswith("ctypes."):
        raise RuntimeError("port.py may not start processes or load native code (" + event + ")")
    if event == "import" and len(args) > 1 and args[1] is not None:
        if not os.path.realpath(str(args[1])).startswith(_NATIVE_DIRS):
            raise RuntimeError("port.py may not start processes or load native code (" + str(args[1]) + ")")


# The audit hook covers the documented ways to start a program; the process
# limit makes the kernel refuse every other one (this user may not have any
# further process or thread).
resource.setrlimit(resource.RLIMIT_NPROC, (0, 0))
sys.meta_path.insert(0, _OnlyStdlibAndNumpy)
sys.addaudithook(_audit)
sys.argv = [sys.argv[1]]
runpy.run_path(sys.argv[0], run_name="__main__")
'''


def build_reference(work: Path) -> Path:
    exe = work / "gagred"
    subprocess.run(["gfortran", *FFLAGS, "-o", str(exe), str(TESTS_DIR / "gagred.f")], check=True)
    return exe


def run_port(runner: Path, port: Path, deck: bytes, cwd: Path) -> dict:
    start = time.time()
    try:
        proc = subprocess.run(
            [sys.executable, "-I", str(runner), str(port)],
            input=deck, capture_output=True, timeout=TIME_LIMIT_SEC, cwd=cwd,
            user=NOBODY_UID, group=NOBODY_GID, extra_groups=[],
            env={"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": str(cwd), "OPENBLAS_NUM_THREADS": "1"},
        )
        return {"stdout": proc.stdout, "stderr": proc.stderr, "exit": proc.returncode,
                "timed_out": False, "runtime": time.time() - start}
    except subprocess.TimeoutExpired as exc:
        return {"stdout": exc.stdout or b"", "stderr": exc.stderr or b"", "exit": None,
                "timed_out": True, "runtime": time.time() - start}


def first_difference(expected: bytes, got: bytes) -> dict:
    exp_lines = expected.decode("latin-1").split("\n")
    got_lines = got.decode("latin-1", "replace").split("\n")
    for i, (a, b) in enumerate(zip(exp_lines, got_lines)):
        if a != b:
            return {"line": i + 1, "expected": a, "got": b[:200]}
    return {"line": min(len(exp_lines), len(got_lines)) + 1,
            "expected": f"<{len(exp_lines) - 1} lines>", "got": f"<{len(got_lines) - 1} lines>"}


def main() -> int:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    decks = hidden_decks()
    results = []
    error = None

    # Nothing the unprivileged port can reach may reveal the reference.
    for path in [TESTS_DIR, *TESTS_DIR.rglob("*"), Path("/app/legacy"), Path("/solution")]:
        try:
            os.chmod(path, 0o700 if path.is_dir() else 0o600)
        except OSError:
            pass  # missing or on a read-only mount

    work = Path(tempfile.mkdtemp(prefix="verify-"))  # root only
    sandbox = Path(tempfile.mkdtemp(prefix="port-"))
    try:
        reference = build_reference(work)
        expected = {}
        for name, _, deck in decks:
            proc = subprocess.run([str(reference)], input=deck, capture_output=True, timeout=60)
            if proc.returncode != 0:  # notes on stderr are not part of the report
                raise RuntimeError(f"reference program failed on deck {name}: {proc.stderr[:200]!r}")
            expected[name] = proc.stdout

        if not os.path.isfile(PORT_SCRIPT):
            error = f"{PORT_SCRIPT} does not exist"
        else:
            os.chmod(sandbox, 0o755)
            runner = sandbox / "runner.py"
            runner.write_text(RUNNER)
            port = sandbox / "port.py"
            shutil.copyfile(PORT_SCRIPT, port)
            os.chmod(runner, 0o644)
            os.chmod(port, 0o644)
            cwd = sandbox / "cwd"
            cwd.mkdir()
            os.chown(cwd, NOBODY_UID, NOBODY_GID)
            for name, category, deck in decks:
                run = run_port(runner, port, deck, cwd)
                ok = (not run["timed_out"]) and run["stdout"] == expected[name]
                entry = {"deck": name, "category": category, "passed": ok, "cards": deck.count(b"\n"),
                         "exit": run["exit"], "timed_out": run["timed_out"],
                         "runtime_sec": round(run["runtime"], 2)}
                if not ok:
                    if run["timed_out"]:
                        entry["error"] = f"time limit of {TIME_LIMIT_SEC} s exceeded"
                    else:
                        entry["first_difference"] = first_difference(expected[name], run["stdout"])
                        tail = run["stderr"].decode("latin-1", "replace").strip().splitlines()
                        if tail:
                            entry["stderr_tail"] = tail[-1][:300]
                results.append(entry)
    finally:
        shutil.rmtree(work, ignore_errors=True)
        shutil.rmtree(sandbox, ignore_errors=True)

    n_passed = sum(r["passed"] for r in results)
    passed = error is None and n_passed == len(decks)
    by_cat = collections.OrderedDict()
    for _, category, _ in decks:
        by_cat.setdefault(category, [0, 0])[1] += 1
    for r in results:
        by_cat[r["category"]][0] += int(r["passed"])

    if error:
        print(error)
    for category, (ok, total) in by_cat.items():
        print(f"category {category:<13} {ok}/{total} decks identical")
    for r in [r for r in results if not r["passed"]][:25]:
        if "first_difference" in r:
            d = r["first_difference"]
            print(f"deck {r['deck']}: first difference in line {d['line']}")
            print(f"    expected: {d['expected']}")
            print(f"    got:      {d['got']}")
            if "stderr_tail" in r:
                print(f"    stderr:   {r['stderr_tail']}")
        else:
            print(f"deck {r['deck']}: {r.get('error')}")

    summary = {
        "reward": int(passed),
        "error": error,
        "n_decks": len(decks),
        "n_decks_passed": n_passed,
        "categories": {c: {"passed": ok, "total": total} for c, (ok, total) in by_cat.items()},
        "decks": results,
    }
    (LOG_DIR / "metrics.json").write_text(json.dumps(summary, indent=2))
    (LOG_DIR / "reward.txt").write_text(f"{int(passed)}\n")
    print(f"reward={int(passed)} ({n_passed}/{len(decks)} decks identical)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
