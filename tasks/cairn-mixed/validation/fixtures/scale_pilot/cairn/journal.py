"""The manifest is the publication point for a generation change."""
import json
import os
import re
from pathlib import Path

from . import hooks
from .codec import (apply_record, decode_frames, durable_file, encode, integer,
                    object_fields, read_bytes_at, sync_directory,
                    validate_snapshot, write_all)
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
    manifest_file = root / "MANIFEST"
    if not manifest_file.exists():
        raise Corruption("manifest missing")
    try:
        raw = read_bytes_at(manifest_file)
        manifest = json.loads(raw.decode("utf-8"))
        if not object_fields(manifest, ("generation",)) or not integer(manifest["generation"]):
            raise Corruption("manifest schema")
        generation = manifest["generation"]
        snapshot_file = root / f"snapshot.{generation}"
        if not snapshot_file.exists():
            raise Corruption("snapshot missing")
        snap_raw = read_bytes_at(snapshot_file)
        objects, snap_end = decode_frames(snap_raw, False)
        if len(objects) != 1 or snap_end != len(snap_raw):
            raise Corruption("snapshot frame count")
        seq, state = validate_snapshot(objects[0])
        wal = root / f"wal.{generation}"
        if not wal.exists():
            raise Corruption("wal missing")
        raw = read_bytes_at(wal)
        records, valid_end = decode_frames(raw, True)
        for record in records:
            seq = apply_record(state, seq, record)
    except (OSError, ValueError, UnicodeError) as exc:
        raise Corruption("unreadable published state") from exc
    if valid_end != len(raw):
        with wal.open("r+b") as stream:
            stream.truncate(valid_end)
            stream.flush()
            os.fsync(stream.fileno())
    return generation, seq, state


def append(root, generation, seq, writes):
    items = sorted(writes.items()) if isinstance(writes, dict) else sorted(writes)
    frame = encode({"sequence": seq, "writes": items})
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


def compact(root, generation, seq, entries_or_state):
    new = generation + 1
    if isinstance(entries_or_state, dict):
        entries = [[key, version, value] for key, (version, value) in sorted(entries_or_state.items())]
    else:
        entries = entries_or_state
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
