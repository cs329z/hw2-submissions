"""The manifest is the publication point for a generation change."""
import json
import os
import re
from pathlib import Path

from . import hooks
from .codec import (decode_frames, durable_file, encode, integer,
                    object_fields, sync_directory, validate_snapshot,
                    validate_wal_record, write_all)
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


def load(root):
    """Called under LOCK. Validate everything before repairing any torn tail."""
    try:
        manifest = json.loads((root / "MANIFEST").read_text(encoding="utf-8"))
        if not object_fields(manifest, ("generation",)) or not integer(manifest["generation"]):
            raise Corruption("manifest schema")
        generation = manifest["generation"]
        objects, _ = decode_frames((root / f"snapshot.{generation}").read_bytes(), False)
        if len(objects) != 1:
            raise Corruption("snapshot frame count")
        seq, state = validate_snapshot(objects[0])
        wal = root / f"wal.{generation}"
        raw = wal.read_bytes()
        records, valid_end = decode_frames(raw, True)
        for record in records:
            seq, writes = validate_wal_record(record, seq + 1)
            for k, v in writes:
                state[k] = (seq, v)
    except (OSError, ValueError, UnicodeError) as exc:
        raise Corruption("unreadable published state") from exc
    if valid_end != len(raw):
        with wal.open("r+b") as stream:
            stream.truncate(valid_end)
            stream.flush()
            os.fsync(stream.fileno())
    return generation, seq, state


def append(root, generation, seq, writes):
    frame = encode({"sequence": seq, "writes": sorted(writes.items())})
    fd = os.open(root / f"wal.{generation}", os.O_WRONLY | os.O_APPEND)
    try:
        middle = len(frame) // 2
        write_all(fd, frame[:middle])
        # fsync the half-record only when deliberately injecting a partial crash.
        if os.environ.get("CAIRN_CRASH_AT") == "commit.partial":
            os.fsync(fd)
        hooks.hit("commit.partial")
        write_all(fd, frame[middle:])
        os.fsync(fd)
        hooks.hit("commit.durable")
    finally:
        os.close(fd)
    return len(frame)


def compact(root, generation, seq, state):
    new = generation + 1
    entries = [[key, version, value] for key, (version, value) in sorted(state.items())]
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
