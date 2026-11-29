"""Run the agent's backtester in-process with process creation blocked.

    python /tests/guarded_run.py /app/backtest.py --prices ... --rule ... --start ... --end ...

The task requires a self-contained Python reimplementation of the legacy tool.
The legacy service is still running while the verifier works, so this guard
stops the script from opening network connections (which is how it would reach
the service) and from executing other programs. Pure Python, numpy and pandas
are unaffected.
"""

import os
import runpy
import sys

BLOCKED = {
    # starting other programs
    "subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn",
    "os.fork", "os.forkpty", "pty.spawn",
    # network access
    "socket.connect", "socket.bind", "socket.sendto", "socket.sendmsg",
    "socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr",
    "urllib.Request", "http.client.connect",
}


def guard(event, args):
    if event in BLOCKED:
        sys.stderr.write(f"blocked: backtest.py tried to use the network or start another process ({event})\n")
        sys.stderr.flush()
        os._exit(97)


script = sys.argv[1]
sys.argv = sys.argv[1:]
sys.path.insert(0, os.path.dirname(os.path.abspath(script)))
sys.addaudithook(guard)
runpy.run_path(script, run_name="__main__")
