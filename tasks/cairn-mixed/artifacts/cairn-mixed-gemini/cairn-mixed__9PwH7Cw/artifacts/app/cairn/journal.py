"""The manifest is the publication point for a generation change."""
import json
import os
import re
from pathlib import Path

from . import hooks
from .codec import (durable_file, encode, sync_directory, write_all)
from .errors import Corruption


def publish(root, generation):
    durable_file(root / "MANIFEST.tmp", json.dumps({"generation": generation}).encode())
    os.replace(root / "MANIFEST.tmp", root / "MANIFEST")
    sync_directory(root)


def initialize(root):
    if (root / "MANIFEST").exists():
        return
    if any(p.name != "LOCK" for p in root.iterdir()):
        raise Corruption("manifest missing in nonempty store")
    durable_file(root / "snapshot.0", encode({"sequence": 0, "entries": []}))
    durable_file(root / "wal.0", b"")
    sync_directory(root)
    publish(root, 0)


def append(root, generation, seq, writes):
    frame = encode({"sequence": seq, "writes": sorted(writes.items())})
    fd = os.open(root / f"wal.{generation}", os.O_WRONLY | os.O_APPEND)
    try:
        middle = len(frame) // 2
        write_all(fd, frame[:middle])
        if os.environ.get("CAIRN_CRASH_AT") == "commit.partial":
            os.fsync(fd)
        hooks.hit("commit.partial")
        write_all(fd, frame[middle:])
        os.fsync(fd)
        hooks.hit("commit.durable")
    finally:
        os.close(fd)
    return len(frame)


def compact(root, generation, seq, entries):
    new = generation + 1
    durable_file(root / f"snapshot.{new}", encode({"sequence": seq, "entries": entries}))
    hooks.hit("compact.snapshot")
    durable_file(root / f"wal.{new}", b"")
    sync_directory(root)
    hooks.hit("compact.ready")
    publish(root, new)
    hooks.hit("compact.publish")
    keep = {f"snapshot.{new}", f"wal.{new}"}
    for path in root.iterdir():
        if path.name == "MANIFEST.tmp" or (re.fullmatch(r"(?:snapshot|wal)\.\d+", path.name)
                                           and path.name not in keep):
            path.unlink()
    sync_directory(root)
    hooks.hit("compact.cleanup")
