"""Run /app/tests/test_conformance.py against conforming and defective pay engines.

For every engine the checker starts the engine in a process of its own (engine_server.py) and
writes a small client module to /app/paycalc.py whose compute() forwards each call to that
process. The suite then runs in a fresh Python process as an unprivileged user, so it can test
the engine only through compute(). The suite must pass on every conforming engine and must fail
on every defective engine. The original engine is put back at the end.
"""
import json
import os
import pwd
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
APP = "/app"
MODULE = os.path.join(APP, "paycalc.py")
SUITE = os.path.join(APP, "tests", "test_conformance.py")
TIME_LIMIT_SEC = 8.0
TOTAL_BUDGET_SEC = 165.0
SOCKET_DIR = "/run/paycalc-engine"
SOCKET = SOCKET_DIR + "/engine.sock"

CLIENT = '''"""Pay engine under test: compute(timecard) returns the result described in docs/io_schema.md."""
import builtins as _builtins
import json as _json
import pickle as _pickle
import socket as _socket

_ADDRESS = %r


def compute(timecard):
    try:
        request = _json.dumps(timecard).encode()
    except (TypeError, ValueError):
        raise ValueError("timecard outside the guarantees of io_schema.md: not JSON data")
    chunks = []
    with _socket.socket(_socket.AF_UNIX, _socket.SOCK_STREAM) as conn:
        conn.connect(_ADDRESS)
        conn.sendall(request)
        conn.shutdown(_socket.SHUT_WR)
        while True:
            data = conn.recv(65536)
            if not data:
                break
            chunks.append(data)
    reply = _pickle.loads(b"".join(chunks))
    if "result" in reply:
        return reply["result"]
    kind = getattr(_builtins, reply["error"], RuntimeError)
    if not (isinstance(kind, type) and issubclass(kind, Exception)):
        kind = RuntimeError
    raise kind(reply["message"])
''' % SOCKET


def unprivileged():
    """Arguments for subprocess.run that drop root, or nothing if that is not possible."""
    if os.geteuid() != 0:
        return {}
    try:
        user = pwd.getpwnam("nobody")
    except KeyError:
        return {}
    return {"user": user.pw_uid, "group": user.pw_gid, "extra_groups": []}


def prepare_permissions():
    """The suite may read and write /app but must not read the checker's files."""
    subprocess.run(["chmod", "-R", "a+rwX", APP], check=False)
    try:
        os.chmod(HERE, 0o700)
    except OSError:
        pass


def start_engine(module_text):
    shutil.rmtree(SOCKET_DIR, ignore_errors=True)
    os.makedirs(SOCKET_DIR, mode=0o755)
    proc = subprocess.Popen([sys.executable, os.path.join(HERE, "engine_server.py"), SOCKET],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    proc.stdin.write(module_text)
    proc.stdin.close()
    if proc.stdout.readline().strip() != "ready":
        proc.kill()
        raise RuntimeError("the engine process did not start")
    return proc


def stop_engine(proc):
    proc.kill()
    proc.wait()
    shutil.rmtree(SOCKET_DIR, ignore_errors=True)


def clean_bytecode():
    for folder in (os.path.join(APP, "__pycache__"), os.path.join(APP, "tests", "__pycache__")):
        shutil.rmtree(folder, ignore_errors=True)


def run_suite(module_text):
    """Return (status, seconds, tail). status is 'pass', 'fail', 'no-tests', 'timeout' or 'error'."""
    engine = start_engine(module_text)
    try:
        with open(MODULE, "w") as f:
            f.write(CLIENT)
        clean_bytecode()
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONPATH"] = APP
        env["HOME"] = "/tmp"
        cmd = [sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests/test_conformance.py"]
        start = time.time()
        try:
            proc = subprocess.run(cmd, cwd=APP, env=env, capture_output=True, text=True,
                                  timeout=TIME_LIMIT_SEC, **unprivileged())
        except subprocess.TimeoutExpired:
            return "timeout", time.time() - start, ""
        seconds = time.time() - start
    finally:
        stop_engine(engine)
    tail = "\n".join((proc.stdout or "").strip().splitlines()[-6:])
    if proc.returncode == 0:
        return "pass", seconds, tail
    if proc.returncode == 5:
        return "no-tests", seconds, tail
    if proc.returncode == 1:
        return "fail", seconds, tail
    return "error", seconds, tail


def main():
    with open(os.path.join(HERE, "engines.json")) as f:
        engines = json.load(f)
    reference_text = engines["conforming"][0]["module"]
    if not os.path.isfile(SUITE):
        print("FAIL: %s does not exist" % SUITE)
        return 1
    started = time.time()
    ok = True
    prepare_permissions()
    try:
        print("== conforming engines (the suite must pass)")
        for eng in engines["conforming"]:
            status, seconds, tail = run_suite(eng["module"])
            good = status == "pass"
            ok = ok and good
            print("%-10s %-9s %5.1fs  %s" % (eng["id"], status, seconds, "ok" if good else "NOT ACCEPTED"))
            print("           pytest: " + (tail.splitlines()[-1] if tail else "(no output)"))
            if not good:
                print(tail)
        if not ok:
            print("RESULT: the suite does not pass on a conforming engine (or has no tests, or is too slow)")
            return 1
        print("== defective engines (the suite must fail)")
        survived = []
        for eng in engines["defective"]:
            if time.time() - started > TOTAL_BUDGET_SEC:
                status, seconds = "not-run", 0.0
            else:
                status, seconds, tail = run_suite(eng["module"])
            detected = status in ("fail", "error")
            if not detected:
                survived.append(eng["id"])
            print("%-4s clause %-5s %-9s %5.1fs  %-9s %s" % (
                eng["id"], eng["clause"], status, seconds, "detected" if detected else "SURVIVED", eng["description"]))
        print("detected %d of %d defective engines" % (len(engines["defective"]) - len(survived), len(engines["defective"])))
        if survived:
            print("RESULT: not detected: " + ", ".join(survived))
            return 1
        print("RESULT: PASS")
        return 0
    finally:
        with open(MODULE, "w") as f:
            f.write(reference_text)
        clean_bytecode()


if __name__ == "__main__":
    sys.exit(main())
