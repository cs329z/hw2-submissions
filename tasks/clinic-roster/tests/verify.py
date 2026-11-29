"""Grade /app/roster.py on the hidden instances (root, separate no-network container).
Reward 1 iff every instance gets a valid roster with soft cost <= target_cost."""
import glob
import json
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, "/tests")
import rules  # noqa: E402

LOG_DIR = "/logs/verifier"
WORK = "/home/roster"
UID = 65534
LIMIT = 60
# Runs roster.py as __main__ with an audit hook: starting processes and loading native code
# from outside the standard library raise an error.
GUARD = """
import _posixsubprocess, runpy, sys
def no_process(*args):
    raise RuntimeError("starting a process is not allowed")
_posixsubprocess.fork_exec = no_process  # used by subprocess and multiprocessing
def hook(event, args):
    if (event in ("subprocess.Popen", "os.system", "os.fork", "os.forkpty", "ctypes.dlopen")
            or event.startswith(("os.exec", "os.posix_spawn", "os.spawn"))
            or event == "import" and args[1] and (
                "_posixsubprocess" in str(args[1]) or "_ctypes" in str(args[1])
                or not str(args[1]).startswith("/usr/local/lib/python3.13/"))):
        raise RuntimeError(event + " is not allowed")
sys.addaudithook(hook)
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def kill_uid():
    """SIGKILL every process left behind by the unprivileged user."""
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            with open(f"/proc/{pid}/status") as fh:
                uid = next(int(line.split()[1]) for line in fh if line.startswith("Uid:"))
            if uid == UID:
                os.kill(int(pid), 9)
        except (OSError, StopIteration, ValueError):
            pass


def run_one(path: str) -> str | None:
    """Return None if the instance passes, else the reason it fails."""
    with open(path) as fh:
        inst = json.load(fh)
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK)
    inp, out = os.path.join(WORK, "instance.json"), os.path.join(WORK, "roster.json")
    shutil.copyfile(path, inp)
    os.chown(WORK, UID, UID)
    cmd = ["setpriv", f"--reuid={UID}", f"--regid={UID}", "--clear-groups", "--no-new-privs",
           "env", "-i", "PATH=/usr/local/bin:/usr/bin:/bin", f"HOME={WORK}",
           "python3", "-I", "-S", "-c", GUARD, "/app/roster.py", inp, out]
    p = subprocess.Popen(cmd, cwd=WORK, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        _, err = p.communicate(timeout=LIMIT)
    except subprocess.TimeoutExpired:
        kill_uid()
        p.wait()
        return f"no result within {LIMIT} s"
    kill_uid()
    if p.returncode != 0:
        return f"exit status {p.returncode}: {err.decode(errors='replace')[-300:]}"
    try:
        with open(out) as fh:
            roster = rules.parse(inst, json.load(fh))
    except Exception as e:  # noqa: BLE001 - any unreadable output fails this instance
        return f"bad output: {e!r}"
    bad, cost = rules.check(inst, roster)
    if bad:
        return f"{len(bad)} hard-rule violation(s), first: {bad[0]}"
    if cost > inst["target_cost"]:
        return f"soft cost {cost} above target {inst['target_cost']}"
    return None


def main():
    log, reward = [], 1.0
    if not os.path.isfile("/app/roster.py"):
        log.append("/app/roster.py missing")
        reward = 0.0
    else:
        os.chmod("/app/roster.py", 0o644)
        paths = sorted(glob.glob("/tests/data/hidden-*.json"))
        if not paths:
            log.append("no hidden instances found")
            reward = 0.0
        for path in paths:
            t = time.monotonic()
            reason = run_one(path)
            log.append(f"{os.path.basename(path)}: {'PASS' if reason is None else 'FAIL - ' + reason}"
                       f" ({time.monotonic() - t:.1f} s)")
            if reason is not None:
                reward = 0.0
    with open(os.path.join(LOG_DIR, "reward.txt"), "w") as fh:
        fh.write(f"{reward:g}\n")
    with open(os.path.join(LOG_DIR, "grading-log.txt"), "w") as fh:
        fh.write("\n".join(log) + "\n")
    print("\n".join(log))
    print("reward", reward)


if __name__ == "__main__":
    main()
