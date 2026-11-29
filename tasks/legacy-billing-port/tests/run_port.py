"""Run the agent's port under an audit hook so it cannot lean on the legacy tool.

Usage: python run_port.py /app/port/billing.py invoice --data ... --customer ... --period ...

The legacy build is deleted before grading, but a port could still try to
shell out to it, dlopen a copy, or import a stashed copy of the compiled
module. This launcher blocks process creation and ctypes, and fails the run
if any compiled extension module outside the Python standard library was
loaded. Exit status is the port's own, or 97 for a violation.
"""

import os
import runpy
import sys
import sysconfig
import traceback

BLOCKED = ("subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn",
           "os.fork", "os.forkpty", "pty.spawn")


def hook(event, args):
    if event in BLOCKED or event.startswith("ctypes."):
        raise PermissionError(f"blocked during grading: {event}")


def main() -> None:
    port = os.path.abspath(sys.argv[1])
    sys.argv = [port] + sys.argv[2:]
    sys.path.insert(0, os.path.dirname(port))
    sys.addaudithook(hook)
    code = 0
    try:
        runpy.run_path(port, run_name="__main__")
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)
    except BaseException:
        traceback.print_exc()
        code = 1
    stdlib = [os.path.realpath(sysconfig.get_paths()[k]) for k in ("stdlib", "platstdlib")]
    foreign = sorted(
        name for name, mod in list(sys.modules.items())
        if (getattr(mod, "__file__", None) or "").endswith((".so", ".pyd"))
        and not any(os.path.realpath(mod.__file__).startswith(p + os.sep) for p in stdlib)
    )
    sys.stdout.flush()
    if foreign:
        print(f"non-stdlib compiled modules were loaded: {foreign}", file=sys.stderr)
        sys.stderr.flush()
        os._exit(97)
    sys.stderr.flush()
    os._exit(code)


if __name__ == "__main__":
    main()
