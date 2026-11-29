"""Verifier for the rebuild-find task.

1. Build a fresh fixture directory tree.
2. Run every command below with the real GNU find and record stdout + exit status.
3. Delete the real find, so the agent's program cannot call it.
4. Run the same commands with `python3 /app/myfind.py` and compare.

Reward 1 only if every command matches byte for byte (stdout) and exit status.
stderr is not compared.
"""

import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time

MYFIND = os.environ.get("MYFIND_PATH", "/app/myfind.py")
REAL_FIND = shutil.which("find") or "/usr/bin/find"
T0 = 1_700_000_000  # fixed base mtime (2023-11-14 22:13:20 UTC)
# A correct program finishes each command in well under a second. A hanging
# program fails that command, and once the total budget is spent the remaining
# commands fail too, so the verifier always writes a reward before its timeout.
COMMAND_TIMEOUT = 5
TOTAL_BUDGET = 180

# Every command runs with the fixture root as the working directory.
COMMANDS = [
    # starting points and plain traversal
    [],
    ["."],
    ["data", "src", "-type", "f"],
    ["data/", "-maxdepth", "1"],
    ["src//", "-name", "*.py"],
    ["nope", "data", "-name", "a.csv"],
    ["-P", "links/to_dir"],
    ["data/a.csv", "src/main.py"],
    # -name / -iname / -path / -ipath glob matching
    [".", "-name", "*.py"],
    [".", "-iname", "*.py"],
    [".", "-name", "[bc].csv"],
    [".", "-name", "[!a]*.csv"],
    [".", "-name", "[^a]*.csv"],
    [".", "-name", "\\[brackets\\].py"],
    [".", "-name", "star\\*name"],
    [".", "-name", "back\\\\slash"],
    [".", "-name", ".*"],
    [".", "-maxdepth", "1", "-name", "*"],
    [".", "-name", "[[:upper:]]*"],
    [".", "-name", "?????.csv"],
    [".", "-name", "ü*"],
    [".", "-path", "./data/*"],
    [".", "-path", "./space dir/*"],
    [".", "-ipath", "*/SRC/*.PY"],
    ["src/", "-name", "src"],
    # -type / -xtype / -empty
    [".", "-type", "d"],
    [".", "-type", "f,l"],
    [".", "-type", "p", "-o", "-type", "s"],
    [".", "-xtype", "l"],
    [".", "-empty"],
    [".", "-empty", "-type", "d"],
    # -size (units round up)
    [".", "-size", "-1k"],
    [".", "-size", "+1k", "-type", "f"],
    [".", "-size", "1", "-type", "f"],
    [".", "-size", "-2", "-type", "f"],
    [".", "-size", "512c"],
    [".", "-size", "+1M"],
    [".", "-size", "2M"],
    [".", "-size", "+1G"],
    [".", "-size", "-3w", "-type", "f"],
    # -perm
    [".", "-perm", "644", "-type", "f"],
    [".", "-perm", "-100", "-type", "f"],
    [".", "-perm", "/4000"],
    [".", "-perm", "-1000"],
    [".", "-perm", "/022", "-type", "f"],
    # -newer / -links
    [".", "-newer", "data/a.csv"],
    [".", "!", "-newer", "README.md", "-type", "f"],
    [".", "-links", "2", "-type", "f"],
    [".", "-links", "+1", "-type", "f"],
    # depth options
    [".", "-maxdepth", "1"],
    [".", "-mindepth", "3"],
    [".", "-mindepth", "2", "-maxdepth", "3", "-type", "d"],
    [".", "-maxdepth", "0"],
    [".", "-depth"],
    [".", "-depth", "-name", "nested", "-prune", "-o", "-print"],
    [".", "-type", "f", "-name", "*.txt", "-mindepth", "1"],
    # operators, precedence, -prune, -quit
    [".", "-name", "*.csv", "-o", "-name", "*.py", "-print"],
    [".", "(", "-name", "*.csv", "-o", "-name", "*.py", ")", "-print"],
    [".", "-not", "-type", "d", "-not", "-name", "*.txt"],
    [".", "-type", "f", "-a", "!", "(", "-name", "*.csv", "-or", "-size", "-1", ")"],
    [".", "-path", "*nested*", "-prune", "-o", "-print"],
    [".", "-name", "data", "-prune"],
    [".", "-true", "-false"],
    [".", "-false", "-o", "-name", "leaf.txt"],
    [".", "-name", "b.csv", "-print", "-quit"],
    [".", "-name", "b.csv", "-quit"],
    # output actions
    [".", "-print0"],
    [".", "-name", "*.csv", "-printf", "%p %f %h %P %s %d\\n"],
    [".", "-printf", "%y %m %M %p\\n"],
    ["links", "-printf", "%f -> %l [%y%Y]\\n"],
    [".", "-maxdepth", "1", "-printf", "%H|%P|%h|%f\\n"],
    ["src", "data/a.csv", "data/", "-maxdepth", "0", "-printf", "%h:%f:%P\\n"],
    [".", "-type", "f", "-printf", "%-20f|%8s|%.4f\\n"],
    [".", "-name", "*.txt", "-printf", "%TY-%Tm-%Td %TH:%TM %p\\n"],
    [".", "-name", "*.csv", "-printf", "%T@ %TS %p\\n"],
    [".", "-maxdepth", "1", "-printf", "100%% \\t[%f]\\\\\\n"],
    # -exec
    [".", "-name", "*.csv", "-exec", "echo", "found:", "{}", ";"],
    [".", "-name", "*.csv", "-exec", "echo", "{}", "+"],
    [".", "-name", "*.csv", "-print", "-exec", "echo", "batch", "{}", "+"],
    [".", "-type", "f", "-exec", "test", "-s", "{}", ";", "-print"],
    [".", "-name", "*.py", "-exec", "echo", "<{}>", ";"],
    [".", "-name", "*.csv", "-exec", "false", "{}", "+"],
    [".", "-name", "*.csv", "-exec", "false", ";", "-o", "-print"],
    # symbolic links: -P (default) vs -L
    [".", "-type", "l", "-printf", "%p %Y\\n"],
    ["-L", ".", "-type", "l"],
    ["-L", "links", "-maxdepth", "1", "-printf", "%y %Y %p\\n"],
    ["-L", "links/to_dir", "-maxdepth", "1"],
    ["-L", ".", "-xtype", "l"],
    ["-L", ".", "-name", "*.py"],
]


def write(path, size, mode=0o644):
    with open(path, "wb") as f:
        f.write(bytes((i * 7 + 3) % 251 for i in range(min(size, 4096))))
        if size > 4096:
            f.truncate(size)  # sparse tail keeps the fixture small on disk
    os.chmod(path, mode)


def build_tree(root):
    """Create the fixture. All sizes, modes and mtimes are fixed."""
    d = lambda *p: os.path.join(root, *p)  # noqa: E731
    for sub in ("data/nested/deep/deeper", "data/nested/empty_dir", "src", "shared", "links",
                "special", "space dir"):
        os.makedirs(d(sub), exist_ok=True)
    write(d("README.md"), 120)
    write(d("empty.txt"), 0)
    write(d(".hidden"), 10)
    write(d("Notes.TXT"), 513)
    write(d("ünïcode.txt"), 33)
    write(d("data/a.csv"), 511)
    write(d("data/b.csv"), 512)
    write(d("data/c.CSV"), 1024)
    write(d("data/big.bin"), 1024 * 1024 + 1)
    write(d("data/huge.bin"), 1024 ** 3 + 1)
    write(d("data/nested/deep/deeper/leaf.txt"), 5)
    write(d("src/main.py"), 300, 0o755)
    write(d("src/util.py"), 200)
    write(d("src/secret.key"), 32, 0o600)
    write(d("src/setuid_tool"), 10, 0o4755)
    write(d("src/[brackets].py"), 1)
    write(d("src/star*name"), 1)
    write(d("src/back\\slash"), 1)
    write(d("src/UPPER.PY"), 77, 0o664)
    write(d("shared/hardlink_a"), 7)
    os.link(d("shared/hardlink_a"), d("shared/hardlink_b"))
    os.chmod(d("shared"), 0o1777)
    write(d("space dir/file with spaces.txt"), 3)
    os.symlink("../README.md", d("links/to_file"))
    os.symlink("../src", d("links/to_dir"))
    os.symlink("../nope", d("links/broken"))
    os.symlink("loop_b", d("links/loop_a"))
    os.symlink("loop_a", d("links/loop_b"))
    os.symlink("..", d("links/up"))
    os.mkfifo(d("special/fifo"))
    s = socket.socket(socket.AF_UNIX)
    s.bind(d("special/sock"))
    s.close()

    # Fixed mtimes (some with sub-second parts), children before parents.
    stamps = {}
    entries = []
    for dirpath, dirnames, filenames in os.walk(root, topdown=False):
        for name in sorted(filenames) + sorted(dirnames):
            entries.append(os.path.join(dirpath, name))
    entries.sort()
    for i, path in enumerate(entries):
        stamps[path] = T0 + 3600 * i + (123456789 if i % 3 == 0 else 0) / 1e9
    stamps[d("data/a.csv")] = T0 + 50_000.25
    stamps[d("README.md")] = T0 + 40_000
    for path in sorted(entries, key=lambda p: -p.count(os.sep)):
        ns = int(round(stamps[path] * 1e9))
        os.utime(path, ns=(ns, ns), follow_symlinks=False)
    os.utime(root, ns=(T0 * 10**9, T0 * 10**9))


def run(argv, cwd):
    # Own process group, so a timeout also kills -exec children that would
    # otherwise keep the output pipe open.
    p = subprocess.Popen(argv, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        out, _ = p.communicate(timeout=COMMAND_TIMEOUT)
        return out, p.returncode
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.communicate()
        return b"<timed out>", None


def show(b):
    text = b.decode("utf-8", "backslashreplace")
    lines = text.splitlines() or [""]
    return "\n".join("        " + line for line in lines[:12]) + ("\n        ..." if len(lines) > 12 else "")


def main():
    if not os.path.isfile(MYFIND):
        print(f"FAIL: {MYFIND} does not exist")
        sys.exit(1)
    root = tempfile.mkdtemp(prefix="fixture_")
    build_tree(root)

    expected = [run([REAL_FIND] + argv, root) for argv in COMMANDS]
    # The agent's program must not be able to fall back on the real find.
    if REAL_FIND.startswith("/usr/bin/") and os.environ.get("KEEP_FIND") != "1":
        os.remove(REAL_FIND)

    failures = 0
    deadline = time.monotonic() + TOTAL_BUDGET
    for argv, (want_out, want_rc) in zip(COMMANDS, expected):
        if time.monotonic() > deadline:
            failures += 1
            print(f"MISMATCH: find {' '.join(argv)}\n    not run: total time budget exhausted")
            continue
        got_out, got_rc = run([sys.executable, MYFIND] + argv, root)
        if got_out == want_out and got_rc == want_rc:
            continue
        failures += 1
        print(f"MISMATCH: find {' '.join(argv)}")
        if got_rc != want_rc:
            print(f"    exit status {got_rc}, expected {want_rc}")
        if got_out != want_out:
            print("    expected stdout:\n" + show(want_out))
            print("    got stdout:\n" + show(got_out))

    print(f"{len(COMMANDS) - failures}/{len(COMMANDS)} commands match")
    print("PASS" if failures == 0 else "FAIL")
    sys.exit(0 if failures == 0 else 1)


if __name__ == "__main__":
    main()
