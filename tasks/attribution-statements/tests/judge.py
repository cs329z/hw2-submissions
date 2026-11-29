"""Run a delivered standalone Python program against frozen reports after the session."""
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
from collections import Counter

MAX_BYTES = 1_000_000


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def mismatch(actual, expected):
    if not isinstance(actual, dict) or set(actual) != set(expected):
        return "report shape"
    rows = actual["statements"]
    target = expected["statements"]
    if not isinstance(rows, list) or len(rows) != len(target):
        return "statement row count or type"
    for row, want in zip(rows, target):
        if not isinstance(row,list) or len(row)!=4:
            return "statement row shape"
        if canonical(row[:2]) != canonical(want[:2]):
            return "period or pool"
        if canonical(row[2:]) != canonical(want[2:]):
            return "billable or overflow cents"
    return ""


def posix_limits():
    import resource
    resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_BYTES, MAX_BYTES))
    resource.setrlimit(resource.RLIMIT_CPU, (3, 3))


def run_one(script, directory, run, settings):
    env = {"PATH":os.defpath, "LANG":"C", "HOME":str(directory), "TMPDIR":str(directory)}
    if os.name == "nt":
        for name in ("SystemRoot","TEMP","TMP"):
            if name in os.environ:
                env[name] = os.environ[name]
    with tempfile.TemporaryFile() as output:
        proc = subprocess.Popen([sys.executable,"-I","-B","-S",str(script)], cwd=directory,
                                stdin=subprocess.PIPE, stdout=output, stderr=subprocess.DEVNULL,
                                env=env, **settings)
        try:
            proc.communicate(json.dumps(run).encode(), timeout=4)
        except subprocess.TimeoutExpired:
            return None,"time limit"
        finally:
            if os.name == "posix":
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            elif proc.poll() is None:
                proc.kill()
            proc.wait()
        if proc.returncode:
            return None, "program exit"
        output.seek(0)
        raw = output.read(MAX_BYTES+1)
        if len(raw) > MAX_BYTES:
            return None, "output limit"
    try:
        value=json.loads(raw.decode("utf8"), object_pairs_hook=unique)
        canonical(value)
    except (ValueError,RecursionError):
        return None, "invalid JSON"
    return value, ""


def grade(delivery, fixtures):
    if not delivery.is_file():
        print("FAIL delivery missing")
        return 1
    if delivery.stat().st_size > 2_000_000:
        print("FAIL delivery size limit")
        return 1
    if len(fixtures) != 150:
        raise RuntimeError("expected exactly 150 private fixtures")
    wins = 0
    errors = Counter()
    first = None
    with tempfile.TemporaryDirectory() as base:
        root = Path(base).resolve()
        root.chmod(0o711)
        script = root/"submission.py"
        shutil.copyfile(delivery,script)
        script.chmod(0o444)
        settings = {}
        uid_gid = None
        if os.name == "posix":
            settings.update(start_new_session=True,preexec_fn=posix_limits)
            if os.geteuid() == 0:
                import pwd
                user = pwd.getpwnam("nobody")
                uid_gid = (user.pw_uid,user.pw_gid)
                settings.update(user=user.pw_uid, group=user.pw_gid, extra_groups=[])
        for idx, fixture in enumerate(fixtures,1):
            with tempfile.TemporaryDirectory(dir=root) as case:
                if uid_gid:
                    os.chown(case,*uid_gid)
                value, issue = run_one(script, Path(case), fixture["input"], settings)
            if not issue:
                issue=mismatch(value,fixture["report"])
            if issue:
                errors[issue]+=1
                if first is None:
                    first=f"case {idx} ({issue})"
            else:
                wins+=1
    print(f"Exact reports: {wins}/{len(fixtures)}",flush=True)
    if first:
        print("FAIL "+first)
        print("First difference per mismatched report:",json.dumps(errors,sort_keys=True))
    return int(wins != len(fixtures))


if __name__ == "__main__":
    try:
        cases = [json.loads(line) for line in Path(__file__).with_name("reports.jsonl").read_bytes().splitlines()]
        status = grade(Path(sys.argv[1]),cases)
    except Exception:
        import traceback
        traceback.print_exc()
        status = 2
    sys.exit(status)

