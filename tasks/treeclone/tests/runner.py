"""Runs the candidate's clone() in its own process. It talks to the checker
over two pipes whose fds are given as arguments; clone's own prints go to
stdout as usual."""

import os
import struct
import sys
import traceback

IN, OUT = os.fdopen(int(sys.argv[1]), "rb"), os.fdopen(int(sys.argv[2]), "wb")


def send(tag, values=()):
    OUT.write(tag + struct.pack("<q", len(values)) + struct.pack(f"<{len(values)}d", *values))
    OUT.flush()


def recv():
    tag = IN.read(1)
    n = struct.unpack("<q", IN.read(8))[0]
    return tag, list(struct.unpack(f"<{n}d", IN.read(8 * n)))


def score(points):
    flat = []
    for p in points:
        if len(p) != 5:
            raise ValueError("each point needs 5 features")
        flat.extend(float(v) for v in p)
    send(b"Q", flat)
    tag, vals = recv()
    if tag != b"R":
        raise RuntimeError("query budget exhausted")
    return vals


def main():
    sys.path.insert(0, "/app")
    try:
        from clone import clone
        replica = clone(score)
    except Exception:
        traceback.print_exc()
        send(b"E")
        return
    send(b"D")
    tag, flat = recv()
    out = []
    for i in range(0, len(flat), 5):
        try:
            out.append(float(replica(flat[i:i + 5])))
        except Exception:
            out.append(float("nan"))
    send(b"A", out)


main()
