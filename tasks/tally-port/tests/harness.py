"""Run the candidate /app/tally.py under the task's rules.

Invoked as:  python3 -I -S harness.py /app/tally.py ARGS...

-I ignores PYTHON* environment variables and the user site directory, and -S
skips site-packages, so only the standard library can be imported. The audit
hook below blocks starting other programs and loading native libraries, which
the instruction forbids ("must not run other programs or load native code").
"""

import runpy
import sys

BLOCKED_EVENTS = {
    "subprocess.Popen",
    "os.system",
    "os.exec",
    "os.posix_spawn",
    "os.spawn",
    "os.fork",
    "os.forkpty",
    "pty.spawn",
    "ctypes.dlopen",
}


def audit(event, args):
    if event in BLOCKED_EVENTS:
        raise PermissionError("blocked by the grader: %s" % event)


def main():
    target = sys.argv[1]
    sys.argv = sys.argv[1:]
    sys.addaudithook(audit)
    runpy.run_path(target, run_name="__main__")


if __name__ == "__main__":
    main()
