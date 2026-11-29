"""Run the agent's score.py under an audit hook that forbids starting programs, opening network
connections and loading native code, so it cannot hand the work to the legacy service.

Usage: python3 guard.py <script> [args...]. Audit hooks cannot be removed once added, so the
script cannot undo this. Standard-library extension modules stay allowed.
"""

import importlib.machinery
import os
import runpy
import sys
import sysconfig

BLOCKED = ("subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn", "os.fork",
           "os.forkpty", "pty.spawn", "ctypes.dlopen", "ctypes.dlsym", "os.startfile",
           "socket.__new__", "socket.connect", "socket.getaddrinfo", "socket.gethostbyname")
STDLIB = tuple(sorted({os.path.realpath(sysconfig.get_path(k)) + os.sep for k in ("stdlib", "platstdlib")}))
SUFFIXES = tuple(importlib.machinery.EXTENSION_SUFFIXES)


class Forbidden(RuntimeError):
    pass


def hook(event, args):
    if event in BLOCKED:
        raise Forbidden(f"score.py may not run other programs, open network connections or load native code ({event})")
    if event == "import" and len(args) > 1 and isinstance(args[1], str) and args[1].endswith(SUFFIXES):
        if not os.path.realpath(args[1]).startswith(STDLIB):
            raise Forbidden(f"score.py may not load native code ({args[1]})")


def main():
    script = os.path.abspath(sys.argv[1])
    sys.argv = sys.argv[1:]
    sys.path[0] = os.path.dirname(script)
    sys.addaudithook(hook)
    runpy.run_path(script, run_name="__main__")


if __name__ == "__main__":
    main()
