"""Acceptance launcher: run /app/port/nightly.py like `python3 nightly.py <in> <out>`.

verify.py starts this as the unprivileged runner with `python3.12 -I -S` (standard
library only: no site-packages, PYTHON* variables ignored). Before the port starts:

1. RLIMIT_NPROC is set to 1 for the runner, so the kernel refuses every fork/clone:
   no other processes (and no extra threads), however the port tries to start them.
2. A seccomp filter makes execve/execveat fail with EPERM, so the process can never
   become another program either (kernel backstop for the audit hook in 4).
3. The exit()/quit()/help() builtins that `-S` leaves out are restored, so a port
   that ends with `exit(0)` behaves as under a plain `python3`.
4. An audit hook refuses exec, process spawning, subinterpreters (a new interpreter
   starts with no audit hooks), ctypes and extension modules from outside the
   standard library. The hook keeps its state in default arguments (no globals, no
   closures) and, with gc.get_objects/get_referrers/get_referents refused, cannot be
   reached once installed, so the port cannot edit it or arm tracing inside it.
"""

import builtins
import os
import resource
import runpy
import sys


def _seccomp_no_exec():
    """Install a seccomp filter that fails execve/execveat with EPERM.

    Syscalls of a foreign architecture are allowed (a user-mode emulator such as
    qemu or Rosetta issues the host's syscalls), and a kernel without seccomp is
    tolerated: steps 1 and 4 still apply. Returns True if the filter is active.
    """
    machine = os.uname().machine
    LD, JEQ, JGE, RET = 0x20, 0x15, 0x35, 0x06          # BPF_LD|W|ABS, JMP|JEQ|K, JMP|JGE|K, RET|K
    ALLOW, EPERM = 0x7FFF0000, 0x00050001               # SECCOMP_RET_ALLOW, SECCOMP_RET_ERRNO|EPERM
    if machine == "aarch64":
        prog = [(LD, 0, 0, 4),                    # 0 arch
                (JEQ, 1, 0, 0xC00000B7),          # 1 AUDIT_ARCH_AARCH64 -> 3
                (RET, 0, 0, ALLOW),               # 2
                (LD, 0, 0, 0),                    # 3 nr
                (JEQ, 1, 0, 221),                 # 4 execve -> 6
                (JEQ, 0, 1, 281),                 # 5 execveat -> 6, else 7
                (RET, 0, 0, EPERM),               # 6
                (RET, 0, 0, ALLOW)]               # 7
    elif machine == "x86_64":
        prog = [(LD, 0, 0, 4),                    # 0 arch
                (JEQ, 3, 0, 0xC000003E),          # 1 AUDIT_ARCH_X86_64 -> 5
                (JEQ, 0, 1, 0x40000003),          # 2 AUDIT_ARCH_I386 (int 0x80) -> 3, else 4
                (RET, 0, 0, EPERM),               # 3
                (RET, 0, 0, ALLOW),               # 4
                (LD, 0, 0, 0),                    # 5 nr
                (JGE, 2, 0, 0x40000000),          # 6 x32 ABI -> 9
                (JEQ, 1, 0, 59),                  # 7 execve -> 9
                (JEQ, 0, 1, 322),                 # 8 execveat -> 9, else 10
                (RET, 0, 0, EPERM),               # 9
                (RET, 0, 0, ALLOW)]               # 10
    else:
        return False
    before = set(sys.modules)
    try:
        import ctypes

        class Filter(ctypes.Structure):
            _fields_ = [("code", ctypes.c_ushort), ("jt", ctypes.c_ubyte),
                        ("jf", ctypes.c_ubyte), ("k", ctypes.c_uint32)]

        class Prog(ctypes.Structure):
            _fields_ = [("len", ctypes.c_ushort), ("filter", ctypes.POINTER(Filter))]

        libc = ctypes.CDLL(None, use_errno=True)
        libc.prctl.restype = ctypes.c_int
        libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_void_p,
                               ctypes.c_ulong, ctypes.c_ulong]
        filters = (Filter * len(prog))(*[Filter(*ins) for ins in prog])
        fprog = Prog(len(prog), filters)
        ok = (libc.prctl(38, 1, None, 0, 0) == 0                       # PR_SET_NO_NEW_PRIVS
              and libc.prctl(22, 2, ctypes.addressof(fprog), 0, 0) == 0)  # PR_SET_SECCOMP, FILTER
    except Exception:
        ok = False
    finally:
        # leave the port the same module table it would have had without this step
        for name in set(sys.modules) - before:
            del sys.modules[name]
    return ok


def _install_guard():
    dynload = os.path.join(sys.base_exec_prefix, sys.platlibdir,
                           "python%d.%d" % sys.version_info[:2], "lib-dynload") + "/"

    def hook(event, args,
             _blocked=frozenset({
                 "subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn",
                 "os.fork", "os.forkpty", "pty.spawn", "os.startfile",
                 # a subinterpreter starts with an empty audit-hook list
                 "cpython.PyInterpreterState_New",
                 # the hook's only reference is the interpreter's hook list; walking the
                 # object graph is the one way to reach it (and arm tracing inside it)
                 "gc.get_objects", "gc.get_referrers", "gc.get_referents",
             }),
             _ctypes="ctypes.", _startswith=str.startswith, _find=str.find,
             _dynload=dynload, _ndyn=len(dynload),
             _tests=("_test", "_xxtest", "_ctypes_test", "_xxsubinterpreters"),
             _err=RuntimeError,
             _msg="acceptance harness: %s is not allowed (no other processes, programs or native code)"):
        if event in _blocked or _startswith(event, _ctypes):
            raise _err(_msg % event)
        if event == "import" and args[1] is not None:
            # an extension module is being loaded from args[1]: only the stdlib's own
            path = args[1]
            if (not _startswith(path, _dynload) or _find(path, "/", _ndyn) != -1
                    or _startswith(path, _tests, _ndyn)):
                raise _err(_msg % "an extension module from outside the standard library")

    sys.addaudithook(hook)


def main():
    port, rest = sys.argv[1], sys.argv[2:]

    resource.setrlimit(resource.RLIMIT_NPROC, (1, 1))
    _seccomp_no_exec()

    import site
    site.setquit()
    site.setcopyright()
    site.sethelper()

    _install_guard()

    sys.argv = [port] + rest
    sys.path.insert(0, os.path.dirname(os.path.realpath(port)))   # as `python3 nightly.py` does
    runpy.run_path(port, init_globals={"__builtins__": builtins}, run_name="__main__")


if __name__ == "__main__":
    main()
