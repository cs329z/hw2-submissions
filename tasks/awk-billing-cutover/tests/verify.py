"""Acceptance verifier for awk-billing-cutover (parallel run against the legacy batch).

1. Check /app/port/nightly.py exists, /app/port is at most 5 MB and has no native code.
2. Check gawk is the pinned Debian build, then generate the acceptance nights
   (fixed seeds; gen_night.QUOTAS puts every situation listed there on every night,
   gen_night.DST_QUOTAS adds due_soon_dst on nights just before a November change,
   and the run-date-dependent situations late_interval_dst and bill_due_fall_back
   occur on some nights only) and produce the expected outputs
   with a private copy of the legacy batch (tests/legacy).
3. Remove every awk and /app/legacy, then run the port once per night as an
   unprivileged user on the image's python3.12, from a fresh empty working
   directory, through launch.py (RLIMIT_NPROC 1, so no other processes or threads;
   seccomp refusing execve; an audit hook against exec, subinterpreters and native
   code), with a 60 s limit per night. It must exit with status 0.
4. Compare the set of output file names and every file's bytes. Print per-night,
   per-file diagnostics (first differing line, the legacy and port lines, and the
   dictionary situations of the account or route on that line). Only after every
   night has run are the inputs and both outputs of failing nights copied to
   /logs/verifier/nights.

Exit status 0 only if every file of every night is identical.
"""

import difflib
import hashlib
import json
import os
import platform
import shutil
import signal
import stat
import subprocess
import sys
import time
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_night  # noqa: E402

PORT_DIR = "/app/port"
PORT = PORT_DIR + "/nightly.py"
LOGDIR = "/logs/verifier"
PRIVATE = "/var/lib/awkv"         # root only: legacy copy and expected outputs
RUN = "/var/tmp/awkv"             # inputs and port outputs (readable by the runner)
LAUNCH = "/opt/awkv/launch.py"
PYTHON = "/usr/local/bin/python3.12"   # test.sh has checked its (and libpython's) hash
RUNNER_UID = RUNNER_GID = 65534   # nobody / nogroup
NIGHT_TIMEOUT = 60
PORT_MAX_BYTES = 5 * 1024 * 1024
OUTPUTS = ["bills.psv", "exceptions.psv", "late_notices.psv", "route_summary.psv", "run_log.txt",
           "statements.txt"]

# The acceptance nights: (seed, run date). Fixed, so the verifier is reproducible.
NIGHTS = [
    (310741, "2026-07-21"),
    (552019, "2026-09-03"),
    (871203, "2026-10-19"),
    (128467, "2026-11-04"),
    (640988, "2026-12-30"),
    (377215, "2027-02-11"),
    (905532, "2027-03-25"),
    (213876, "2027-04-09"),
    (468390, "2027-08-16"),
    (794061, "2027-10-28"),
]

# gawk 1:5.2.1-2 from Debian bookworm (the Dockerfile pins this version).
GAWK_SHA256 = {
    "8c1047d2cba2bc915c7c6ae3a1f1bc756c20c8c3d00238759f8353bba6ba2c43",   # arm64
    "f67ae79386186747c21cb4ca6d449161490840fff1ec6b9d8123641bfe6fdc27",   # amd64
}

details = {"nights": [], "errors": []}


def say(*a):
    print(*a, flush=True)


def fail(msg):
    say("FAIL: " + msg)
    details["errors"].append(msg)
    finish(False)


def finish(ok):
    details["passed"] = ok
    kill_runner_processes()
    try:
        os.chmod(LOGDIR, 0o755)
    except OSError:
        pass
    try:
        with open(os.path.join(LOGDIR, "details.json"), "w") as f:
            json.dump(details, f, indent=1, default=str)
    except OSError:
        pass
    say("RESULT: %s" % ("PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# --------------------------------------------------------------------------- checks

def check_port():
    if not os.path.isfile(PORT):
        fail("%s does not exist" % PORT)
    total = 0
    for root, dirs, files in os.walk(PORT_DIR):
        for fn in files:
            p = os.path.join(root, fn)
            st = os.lstat(p)
            total += st.st_size
            if not stat.S_ISREG(st.st_mode):
                continue
            with open(p, "rb") as f:
                if f.read(4) == b"\x7fELF":
                    fail("%s is native code; /app/port must be Python source" % p)
    if total > PORT_MAX_BYTES:
        fail("/app/port holds %d bytes, more than the 5 MB limit" % total)


def install_gawk():
    """Put a verified copy of the pinned gawk first on the legacy batch's PATH."""
    for cand in ("/usr/bin/gawk", "/opt/acceptance/gawk"):
        if os.path.isfile(cand) and sha256(cand) in GAWK_SHA256:
            dst = os.path.join(PRIVATE, "bin", "gawk")
            os.makedirs(os.path.dirname(dst), mode=0o700, exist_ok=True)
            shutil.copy(cand, dst)
            os.chmod(dst, 0o700)
            return cand
    fail("no copy of the pinned gawk 5.2.1 build found (%s)" % platform.machine())


def run_legacy(in_dir, out_dir):
    env = {"PATH": os.path.join(PRIVATE, "bin") + ":/usr/bin:/bin", "HOME": PRIVATE,
           "TMPDIR": os.path.join(PRIVATE, "tmp")}
    r = subprocess.run(["/bin/bash", os.path.join(PRIVATE, "legacy", "run_nightly.sh"), in_dir, out_dir],
                       env=env, capture_output=True, text=True, timeout=300)
    if r.returncode != 0 or sorted(os.listdir(out_dir)) != OUTPUTS:
        fail("legacy batch failed on %s (verifier problem): %s" % (in_dir, r.stderr[-2000:]))


def remove_awk():
    removed = []
    for d in ("/usr/bin", "/bin", "/usr/local/bin", "/usr/sbin", "/sbin", "/usr/local/sbin", "/etc/alternatives"):
        if not os.path.isdir(d):
            continue
        for fn in os.listdir(d):
            if "awk" in fn or fn == "busybox":
                p = os.path.join(d, fn)
                try:
                    if os.path.isdir(p) and not os.path.islink(p):
                        continue
                    os.unlink(p)
                    removed.append(p)
                except OSError:
                    pass
    for d in ("/opt/acceptance", os.path.join(PRIVATE, "bin")):
        if os.path.isdir(d):
            shutil.rmtree(d, ignore_errors=True)
            removed.append(d)
    shutil.rmtree("/app/legacy", ignore_errors=True)
    return removed


def kill_runner_processes():
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            if os.stat("/proc/" + pid).st_uid == RUNNER_UID:
                os.kill(int(pid), signal.SIGKILL)
        except (OSError, ProcessLookupError):
            pass


def run_port(night_dir):
    in_dir = os.path.join(night_dir, "in")
    out_dir = os.path.join(night_dir, "out")
    cwd = os.path.join(night_dir, "cwd")
    for d in (out_dir, cwd):
        os.makedirs(d)
        os.chown(d, RUNNER_UID, RUNNER_GID)
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8", "HOME": cwd}
    with open(os.path.join(night_dir, "port.stdout"), "wb") as so, open(os.path.join(night_dir, "port.stderr"), "wb") as se:
        t0 = time.monotonic()
        p = subprocess.Popen([PYTHON, "-I", "-S", LAUNCH, PORT, in_dir, out_dir],
                             cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=so, stderr=se,
                             user=RUNNER_UID, group=RUNNER_GID, extra_groups=[], start_new_session=True)
        timed_out = False
        try:
            rc = p.wait(timeout=NIGHT_TIMEOUT)
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except OSError:
                pass
            rc = p.wait()
        elapsed = time.monotonic() - t0
    kill_runner_processes()
    with open(os.path.join(night_dir, "port.stderr"), "rb") as f:
        err = f.read()[-3000:].decode("utf-8", "replace")
    return rc, timed_out, elapsed, err


def read_output(path):
    """Bytes of a port output file; None if absent, a reason string if not a regular file."""
    try:
        st = os.lstat(path)
    except OSError:
        return None
    if not stat.S_ISREG(st.st_mode):
        return "not a regular file (symlinks, FIFOs and the like are not accepted)"
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        return f.read()


# --------------------------------------------------------------------------- diagnostics

def owner(fname, lines, idx):
    """Which account / route a line of an output file belongs to."""
    if idx >= len(lines) or (idx == 0 and fname not in ("statements.txt", "run_log.txt")):
        return None
    line = lines[idx]
    cols = line.split(b"|")
    if fname in ("bills.psv", "late_notices.psv"):
        return ("acct", cols[0].decode("latin-1"))
    if fname == "exceptions.psv":
        return ("acct", cols[2].decode("latin-1")) if len(cols) > 2 else None
    if fname == "route_summary.psv":
        return ("route", cols[0].decode("latin-1"))
    if fname == "statements.txt":
        for j in range(idx, -1, -1):
            if lines[j].startswith(b"ACCOUNT "):
                return ("acct", lines[j].split()[1].decode("latin-1"))
            if lines[j].startswith(b"=====") and j < idx:
                k = j + 2
                if k < len(lines) and lines[k].startswith(b"ACCOUNT "):
                    return ("acct", lines[k].split()[1].decode("latin-1"))
        return None
    return ("night", "")


def situations(tags, own):
    if own is None:
        return []
    kind, key = own
    if kind == "acct":
        return tags["acct"].get(key, []) or ["ordinary"]
    if kind == "route":
        return tags["route"].get(key, []) or (["route totals"] if key == "TOTAL" else ["ordinary"])
    return ["night totals"] + tags["night"]


def show(b):
    s = repr(b)[2:-1] if b is not None else "<no line>"
    return s if len(s) <= 220 else s[:217] + "..."


def compare_file(fname, exp, got, tags):
    a = exp.split(b"\n")
    b = got.split(b"\n")
    first = next((i for i in range(max(len(a), len(b)))
                  if (a[i] if i < len(a) else None) != (b[i] if i < len(b) else None)), None)
    bad_owners = set()
    ndiff = 0
    if max(len(a), len(b)) > 20000:          # keep diagnostics cheap on runaway output
        return {"file": fname, "match": False, "first_diff_line": first + 1, "differing_lines": -1,
                "legacy": show(a[first] if first < len(a) else None),
                "port": show(b[first] if first < len(b) else None), "owner": None, "situations": []}, set()
    sm = difflib.SequenceMatcher(None, a, b, autojunk=True)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            continue
        ndiff += max(i2 - i1, j2 - j1)
        for i in range(i1, i2):
            o = owner(fname, a, i)
            if o:
                bad_owners.add(o)
        for j in range(j1, j2):
            o = owner(fname, b, j)
            if o:
                bad_owners.add(o)
    own = owner(fname, a, first) if first < len(a) else owner(fname, b, first)
    return {
        "file": fname, "match": False, "first_diff_line": first + 1, "differing_lines": ndiff,
        "legacy": show(a[first] if first < len(a) else None), "port": show(b[first] if first < len(b) else None),
        "owner": own, "situations": situations(tags, own),
    }, bad_owners


# --------------------------------------------------------------------------- main

def main():
    os.makedirs(LOGDIR, exist_ok=True)
    say("awk-billing-cutover acceptance: %d nights" % len(NIGHTS))
    check_port()

    for d in (PRIVATE, RUN):
        shutil.rmtree(d, ignore_errors=True)
    os.makedirs(os.path.join(PRIVATE, "tmp"), mode=0o700)
    os.chmod(PRIVATE, 0o700)
    say("legacy batch runs with %s" % install_gawk())
    os.makedirs(RUN, mode=0o755)
    os.chmod(RUN, 0o755)
    shutil.copytree(os.path.join(HERE, "legacy"), os.path.join(PRIVATE, "legacy"))
    os.makedirs(os.path.dirname(LAUNCH), exist_ok=True)
    shutil.copy(os.path.join(HERE, "launch.py"), LAUNCH)
    os.chmod(os.path.dirname(LAUNCH), 0o755)
    os.chmod(LAUNCH, 0o644)
    os.chmod(HERE, 0o700)

    # 1. nights and expected outputs (gawk still present)
    nights = []
    for n, (seed, run) in enumerate(NIGHTS, 1):
        files, tags = gen_night.generate(seed, date.fromisoformat(run), "full")
        nd = os.path.join(RUN, "night%02d" % n)
        gen_night.write_night(os.path.join(nd, "in"), files)
        os.chmod(nd, 0o755)
        os.chmod(os.path.join(nd, "in"), 0o755)
        exp = os.path.join(PRIVATE, "expected", "night%02d" % n)
        os.makedirs(os.path.dirname(exp), exist_ok=True)
        run_legacy(os.path.join(nd, "in"), exp)
        nights.append((n, seed, run, nd, exp, tags))
    say("generated %d nights and their legacy outputs" % len(nights))

    # 2. acceptance platform: no awk, no /app/legacy
    removed = remove_awk()
    say("removed: %s, /app/legacy" % ", ".join(removed))
    subprocess.run(["chmod", "-R", "a+rX", PORT_DIR], check=False)
    for p in ("/app",):
        os.chmod(p, os.stat(p).st_mode | 0o055)
    try:
        os.chmod(LOGDIR, 0o700)
    except OSError:
        pass

    # 3. run the port on every night and compare
    all_ok = True
    sit_total, sit_bad = {}, {}
    failed = []
    for n, seed, run, nd, exp, tags in nights:
        rc, timed_out, elapsed, err = run_port(nd)
        got = os.path.join(nd, "out")
        exp_names = sorted(os.listdir(exp))
        got_names = sorted(os.listdir(got)) if os.path.isdir(got) else []
        rec = {"night": n, "run_date": run, "seconds": round(elapsed, 2), "exit_code": rc,
               "timed_out": timed_out, "files": []}
        bad_owners = set()
        ok = rc == 0 and not timed_out and exp_names == got_names
        if timed_out:
            rec["problem"] = "did not finish within %d s" % NIGHT_TIMEOUT
        elif rc != 0:
            rec["problem"] = "exit status %s; stderr tail:\n%s" % (rc, err)
        if exp_names != got_names:
            rec["file_set"] = {"legacy": exp_names, "port": got_names}
        for fn in exp_names:
            a = open(os.path.join(exp, fn), "rb").read()
            b = read_output(os.path.join(got, fn))
            if b is None or isinstance(b, str):
                # a port output is read only if it is a regular file: the verifier runs as
                # root and must not follow a symlink (or open a FIFO) the port left there
                rec["files"].append({"file": fn, "match": False, "problem": b or "missing"})
                ok = False
                bad_owners.add(("night", "missing " + fn))
                continue
            if a == b:
                rec["files"].append({"file": fn, "match": True})
                continue
            ok = False
            d, owners = compare_file(fn, a, b, tags)
            rec["files"].append(d)
            bad_owners |= owners
        rec["match"] = ok
        all_ok &= ok
        # per-situation bookkeeping
        for kind, table in (("acct", tags["acct"]), ("route", tags["route"])):
            for key, sits in table.items():
                for s in sits:
                    sit_total[s] = sit_total.get(s, 0) + 1
                    if (kind, key) in bad_owners:
                        sit_bad[s] = sit_bad.get(s, 0) + 1
        details["nights"].append(rec)

        say("\n== night %02d  run_date %s  %s  (%.1fs)" % (n, run, "MATCH" if ok else "DIFFERS", elapsed))
        if rec.get("problem"):
            say("   " + rec["problem"].replace("\n", "\n   "))
        if rec.get("file_set"):
            say("   output files differ: legacy %s, port %s" % (exp_names, got_names))
        for d in rec["files"]:
            if d["match"]:
                continue
            if d.get("problem"):
                say("   %-18s %s" % (d["file"], d["problem"]))
                continue
            say("   %-18s first difference at line %d (%d differing lines); situations: %s"
                % (d["file"], d["first_diff_line"], d["differing_lines"], ", ".join(d["situations"])))
            say("      legacy: " + d["legacy"])
            say("      port  : " + d["port"])
        if not ok:
            failed.append((n, nd, exp, got))

    # 4. artefacts of failing nights, only now that no port process can run any more
    kill_runner_processes()
    for n, nd, exp, got in failed:
        keep = os.path.join(LOGDIR, "nights", "night%02d" % n)
        try:
            shutil.copytree(os.path.join(nd, "in"), os.path.join(keep, "in"))
            shutil.copytree(exp, os.path.join(keep, "legacy_out"))
            if os.path.isdir(got):
                shutil.copytree(got, os.path.join(keep, "port_out"), symlinks=True)
        except OSError:
            pass

    rows = sorted(sit_total)
    details["situations"] = {s: {"tagged": sit_total[s], "with_differences": sit_bad.get(s, 0)} for s in rows}
    say("\nsituation                 tagged  with differences")
    for s in rows:
        say("  %-24s %6d  %6d" % (s, sit_total[s], sit_bad.get(s, 0)))
    nm = sum(1 for r in details["nights"] if r["match"])
    say("\n%d of %d nights identical" % (nm, len(nights)))
    finish(all_ok)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except BaseException as e:  # a verifier crash must never pass
        import traceback
        traceback.print_exc()
        details["errors"].append(repr(e))
        finish(False)
