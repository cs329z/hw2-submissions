"""Serve one pay engine: read its source from standard input and answer compute() requests.

Each request is one connection on a Unix socket: the client sends the timecard as JSON and closes
its side, the server answers with a pickled dict, either {"result": ...} or {"error": ..., "message": ...}.
"""
import json
import os
import pickle
import socket
import sys


def read_all(conn):
    chunks = []
    while True:
        data = conn.recv(65536)
        if not data:
            return b"".join(chunks)
        chunks.append(data)


def main():
    address = sys.argv[1]
    namespace = {"__name__": "paycalc"}
    exec(compile(sys.stdin.read(), "paycalc.py", "exec"), namespace)
    compute = namespace["compute"]
    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(address)
    os.chmod(address, 0o666)
    server.listen(64)
    print("ready", flush=True)
    while True:
        conn, _ = server.accept()
        with conn:
            try:
                conn.settimeout(5.0)
                try:
                    reply = {"result": compute(json.loads(read_all(conn)))}
                except Exception as exc:
                    reply = {"error": type(exc).__name__, "message": str(exc)}
                conn.sendall(pickle.dumps(reply))
            except OSError:
                pass


if __name__ == "__main__":
    main()
