"""Opaque single-slot file intake. Correctness is evaluated after the session."""
import os
import sys
import tempfile
from pathlib import Path


def receive(stream, dest):
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as pending:
        while block := stream.read(65536):
            pending.write(block)
        name = pending.name
    os.replace(name, dest)
    print("RECEIVED")


if __name__ == "__main__":
    receive(sys.stdin.buffer, Path(__file__).resolve().with_name("attribution.delivery"))
