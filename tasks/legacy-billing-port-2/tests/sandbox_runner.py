"""Run a candidate billcalc.py with process spawning and native loading blocked.

The instruction requires a pure standard-library Python port. This wrapper
enforces that at grading time, so a submission cannot pass by shelling out to
a stashed copy of the legacy binary. Usage: sandbox_runner.py <script>
"""

import runpy
import sys

BLOCKED = (
    "os.system",
    "os.exec",
    "os.posix_spawn",
    "os.spawn",
    "os.fork",
    "os.forkpty",
    "pty.spawn",
    "subprocess.Popen",
    "ctypes.dlopen",
    "ctypes.dlsym",
    "socket.connect",
)


def audit(event: str, args: tuple) -> None:
    if event in BLOCKED:
        raise RuntimeError(f"{event} is not allowed: billcalc.py must be pure Python")


script = sys.argv[1]
sys.argv = [script]
sys.addaudithook(audit)
runpy.run_path(script, run_name="__main__")
