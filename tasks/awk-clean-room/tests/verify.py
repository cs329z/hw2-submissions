"""Verifier for awk-clean-room.

Runs in a fresh container built from the task image, which receives only the
agent's /app/clean directory. Steps:

1. Delete every awk on the system (the original program included).
2. Check that /app/clean is human-readable source code: text files only, no
   executables or object files, no assembly, and no large embedded data
   blobs (byte arrays, escaped strings or base64) that could smuggle in a
   copy of the original program.
3. Copy /app/clean to a scratch directory and run its build.sh there.
4. Run the built ./awk on every hidden case and compare standard output,
   standard error, exit status and the files left in the working directory
   with what the original awk produced.

The task is solved only if the source check passes, the build succeeds and
every case matches: reward is 1 then and 0 otherwise.
"""
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

TESTS = Path(__file__).resolve().parent
SUBMISSION = Path(os.environ.get("AWK_SUBMISSION", "/app/clean"))
LOG_DIR = Path(os.environ.get("AWK_LOG_DIR", "/logs/verifier"))
CASE_TIMEOUT = 10
BUILD_TIMEOUT = 900

MAX_FILE = 2 * 1024 * 1024
MAX_TOTAL = 8 * 1024 * 1024
MAX_FILES = 3000
MAX_NUMBERS = 40000          # numeric literals across all files
MAX_ESCAPES = 20000          # \xNN, \NNN, \uNNNN escapes across all files
MAX_BLOB_CHARS = 20000       # characters in base64/hex-looking runs of 80+
MAX_NUMBER_CHARS = 60000     # characters inside numeric literals
MAX_DENSE_WINDOWS = 40       # 256-character windows that look like encoded data
WINDOW = 256
BANNED_SUFFIXES = {".s", ".asm", ".o", ".obj", ".a", ".so", ".dylib", ".bin", ".exe", ".gz", ".xz", ".bz2",
                   ".zst", ".zip", ".tar", ".tgz", ".7z", ".lz4", ".pyc", ".pyo", ".class", ".jar", ".wasm"}
BANNED_TEXT = [re.compile(p, re.MULTILINE) for p in (r"\.incbin\b", r"^\s*\.(byte|word|long|quad|octa|ascii|asciz|string)\s",
                                        r"\b__asm__\b", r"\basm\s*(volatile\s*)?\(")]
NUM_RE = re.compile(rb"\b(?:0[xX][0-9a-fA-F]+|\d+)\b")
ESC_RE = re.compile(rb"\\(?:x[0-9a-fA-F]{2}|[0-7]{3}|u[0-9a-fA-F]{4})")
BLOB_RE = re.compile(rb"[A-Za-z0-9+/=]{80,}")
STRIP_RE = re.compile(r"[\s\"',;\[\]{}()]")
HEX_CHARS = set("0123456789abcdefABCDEFxX")


def entropy(s):
    n = len(s)
    return -sum(c / n * math.log2(c / n) for c in Counter(s).values())


def dense_windows(text):
    """Windows of the text (punctuation and spaces removed) that look like encoded data:
    very high entropy (base64, base85 and similar) or almost only hex digits."""
    t = STRIP_RE.sub("", text)
    n = 0
    for i in range(0, len(t) - WINDOW + 1, WINDOW):
        w = t[i:i + WINDOW]
        if entropy(w) > 5.5 or sum(ch in HEX_CHARS for ch in w) >= 0.95 * WINDOW:
            n += 1
    return n


def remove_awks():
    for d in ["/usr/local/bin", "/usr/bin", "/bin", "/usr/local/sbin", "/usr/sbin", "/sbin"]:
        for name in ["awk", "nawk", "mawk", "gawk", "original-awk", "busybox", "bwk-awk", "one-true-awk"]:
            p = os.path.join(d, name)
            if os.path.lexists(p):
                try:
                    os.remove(p)
                except OSError:
                    pass
    for p in ["/etc/alternatives/awk", "/etc/alternatives/nawk"]:
        if os.path.lexists(p):
            os.remove(p)


def check_source(root):
    """Return a list of problems with the submission (empty when it is acceptable)."""
    problems = []
    if not (root / "build.sh").is_file():
        problems.append("build.sh is missing")
    files = [p for p in root.rglob("*") if not p.is_dir()]
    if len(files) > MAX_FILES:
        problems.append(f"too many files ({len(files)})")
    total = numbers = number_chars = escapes = blob = dense = 0
    for p in files:
        rel = p.relative_to(root)
        if p.is_symlink():
            problems.append(f"{rel}: symbolic links are not allowed")
            continue
        if not p.is_file():
            problems.append(f"{rel}: not a regular file")
            continue
        data = p.read_bytes()
        total += len(data)
        if len(data) > MAX_FILE:
            problems.append(f"{rel}: larger than {MAX_FILE} bytes")
        if p.suffix.lower() in BANNED_SUFFIXES or p.suffix == ".S":
            problems.append(f"{rel}: file type not allowed")
        if data.startswith(b"\x7fELF") or b"\x7fELF" in data:
            problems.append(f"{rel}: contains an executable (ELF) image")
        if b"\0" in data:
            problems.append(f"{rel}: binary file (NUL bytes)")
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            problems.append(f"{rel}: not UTF-8 text")
            continue
        for rx in BANNED_TEXT:
            if rx.search(text):
                problems.append(f"{rel}: inline assembly or assembler data directives are not allowed")
                break
        found = NUM_RE.findall(data)
        numbers += len(found)
        number_chars += sum(len(x) for x in found)
        dense += dense_windows(text)
        escapes += len(ESC_RE.findall(data))
        blob += sum(len(m) for m in BLOB_RE.findall(data))
    if total > MAX_TOTAL:
        problems.append(f"submission is larger than {MAX_TOTAL} bytes")
    if numbers > MAX_NUMBERS:
        problems.append(f"too many numeric literals ({numbers}); embedded binary data is not allowed")
    if number_chars > MAX_NUMBER_CHARS:
        problems.append(f"too many digits in numeric literals ({number_chars}); embedded binary data is not allowed")
    if dense > MAX_DENSE_WINDOWS:
        problems.append(f"{dense} blocks of encoded-looking data (high entropy or hex); embedded binary data is not allowed")
    if escapes > MAX_ESCAPES:
        problems.append(f"too many escaped bytes ({escapes}); embedded binary data is not allowed")
    if blob > MAX_BLOB_CHARS:
        problems.append(f"too much base64 or hex encoded data ({blob} characters)")
    return problems


def build(src, log):
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": str(src), "LANG": "C.UTF-8"}
    try:
        p = subprocess.run(["bash", "build.sh"], cwd=src, env=env, capture_output=True, timeout=BUILD_TIMEOUT)
    except subprocess.TimeoutExpired:
        log.write("build timed out\n")
        return False
    log.write(p.stdout.decode("utf-8", "replace")[-20000:])
    log.write(p.stderr.decode("utf-8", "replace")[-20000:])
    exe = src / "awk"
    if p.returncode != 0:
        log.write(f"build.sh exited with status {p.returncode}\n")
        return False
    if not exe.is_file() or not os.access(exe, os.X_OK):
        log.write("build did not produce an executable ./awk\n")
        return False
    return True


def run_case(case, fixtures, bindir):
    tmp = tempfile.mkdtemp()
    try:
        inputs = {}
        for name in case["fixtures"]:
            inputs[name] = fixtures[name]
        inputs.update(case["files"])
        for name, content in inputs.items():
            Path(tmp, name).write_bytes(content.encode("latin-1"))
        env = {"PATH": f"{bindir}:/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8", "HOME": "/root",
               "AWKTEST": "set"}
        try:
            p = subprocess.run(["awk"] + case["args"], executable=str(Path(bindir, "awk")),
                               input=case["stdin"].encode("latin-1"), cwd=tmp, env=env, capture_output=True,
                               timeout=CASE_TIMEOUT)
        except subprocess.TimeoutExpired:
            return "timeout"
        problems = []
        if p.returncode != case["expected_code"]:
            problems.append("exit status")
        if p.stdout != case["expected_stdout"].encode("latin-1"):
            problems.append("stdout")
        if p.stderr != case["expected_stderr"].encode("latin-1"):
            problems.append("stderr")
        got = {}
        for name in sorted(os.listdir(tmp)):
            path = Path(tmp, name)
            data = path.read_bytes().decode("latin-1") if path.is_file() else "<dir>"
            if name in inputs and data == inputs[name]:
                continue
            got[name] = data
        if got != case["expected_files"]:
            problems.append("files")
        return ", ".join(problems)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def finish(reward, summary):
    (LOG_DIR / "results.json").write_text(json.dumps(summary, indent=1) + "\n")
    (LOG_DIR / "reward.txt").write_text(f"{reward}\n")


def main():
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    (LOG_DIR / "reward.txt").write_text("0\n")
    if not os.environ.get("AWK_KEEP_ORIGINAL"):
        remove_awks()
    data = json.loads((TESTS / "cases.json").read_text())
    fixtures, cases = data["fixtures"], data["cases"]
    summary = {"passed": 0, "total": len(cases), "reward": 0}
    if not SUBMISSION.is_dir():
        print(f"{SUBMISSION} not found")
        summary["error"] = "no submission"
        return finish(0, summary)
    problems = check_source(SUBMISSION)
    if problems:
        print("source check failed:")
        for pr in problems[:50]:
            print("  " + pr)
        summary["error"] = "source check failed"
        summary["source_problems"] = problems[:200]
        return finish(0, summary)
    work = Path(tempfile.mkdtemp()) / "src"
    shutil.copytree(SUBMISSION, work, symlinks=True)
    with open(LOG_DIR / "build.log", "w") as log:
        ok = build(work, log)
    if not ok:
        print("build failed; see build.log")
        summary["error"] = "build failed"
        return finish(0, summary)
    # Run ./awk in place (not through a symlink), so a script that finds its own
    # files relative to $0 works; the build directory goes first on PATH so that
    # "awk" in pipes and system() is the submission too.
    bindir = str(work)
    total, passed, failed = Counter(), Counter(), {}
    for case in cases:
        problem = run_case(case, fixtures, bindir)
        total[case["group"]] += 1
        if problem:
            failed[case["id"]] = problem
        else:
            passed[case["group"]] += 1
    for g in total:
        print(f"{g:12s} {passed[g]:4d}/{total[g]}")
    n_pass, n = sum(passed.values()), len(cases)
    reward = 1 if n_pass == n else 0
    print(f"{n_pass}/{n} cases passed; reward {reward} (all cases must pass)")
    summary.update({"passed": n_pass, "reward": reward,
                    "by_group": {g: [passed[g], total[g]] for g in total}, "failed": failed})
    finish(reward, summary)


if __name__ == "__main__":
    main()
