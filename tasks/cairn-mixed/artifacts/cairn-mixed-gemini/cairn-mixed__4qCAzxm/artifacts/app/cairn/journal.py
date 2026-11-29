"""The manifest is the publication point for a generation change."""
import json
import os
import re
from pathlib import Path

from . import hooks
from .codec import (decode_file_mmap, decode_file_offset_mmap, durable_file,
                    encode, integer, object_fields, sync_directory,
                    validate_record_writes, validate_snapshot_entries, write_all)
from .errors import Corruption
from .state import DurableState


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


def read_manifest(root):
    manifest_path = root / "MANIFEST"
    try:
        data = manifest_path.read_bytes()
        manifest = json.loads(data.decode("utf-8"))
        if not object_fields(manifest, ("generation",)) or not integer(manifest["generation"]):
            raise Corruption("manifest schema")
        st = manifest_path.stat()
        manifest_meta = (st.st_ino, st.st_size, st.st_mtime_ns)
        return manifest["generation"], manifest_meta
    except Corruption:
        raise
    except Exception as exc:
        raise Corruption("manifest read error") from exc


def load_full(root):
    """Full load from disk under LOCK."""
    generation, manifest_meta = read_manifest(root)
    snap_path = root / f"snapshot.{generation}"
    wal_path = root / f"wal.{generation}"

    if not snap_path.exists() or not wal_path.exists():
        raise Corruption("published files missing")

    # Load snapshot
    snap_objs, _, _ = decode_file_mmap(snap_path, False)
    if len(snap_objs) != 1:
        raise Corruption("snapshot frame count")
    seq, base_keys, base_versions, base_values = validate_snapshot_entries(snap_objs[0])
    
    state = DurableState(generation, seq, base_keys, base_versions, base_values)
    
    # Load wal
    wal_objs, valid_end, wal_size = decode_file_mmap(wal_path, True)
    cur_seq = seq
    for rec in wal_objs:
        validate_record_writes(cur_seq, rec)
        state.apply_record(rec)
        cur_seq = rec["sequence"]

    if valid_end != wal_size:
        with wal_path.open("r+b") as stream:
            stream.truncate(valid_end)
            stream.flush()
            os.fsync(stream.fileno())
        wal_size = valid_end

    st_wal = wal_path.stat()
    wal_meta = (st_wal.st_ino, wal_size, st_wal.st_mtime_ns)
    return state, manifest_meta, wal_meta, valid_end


def refresh(root, cached_state, cached_manifest_meta, cached_wal_meta, cached_wal_offset):
    """
    Tries incremental load under LOCK.
    If manifest changed or wal truncated/replaced, falls back to load_full.
    Returns (state, manifest_meta, wal_meta, wal_offset)
    """
    if cached_state is None:
        return load_full(root)

    manifest_path = root / "MANIFEST"
    try:
        st_man = manifest_path.stat()
        current_man_meta = (st_man.st_ino, st_man.st_size, st_man.st_mtime_ns)
    except Exception as exc:
        raise Corruption("manifest missing") from exc

    if current_man_meta != cached_manifest_meta:
        # Generation changed or manifest edited
        return load_full(root)

    wal_path = root / f"wal.{cached_state.generation}"
    try:
        st_wal = wal_path.stat()
    except Exception as exc:
        raise Corruption("wal missing") from exc

    current_wal_meta = (st_wal.st_ino, st_wal.st_size, st_wal.st_mtime_ns)
    if current_wal_meta == cached_wal_meta:
        # No change to WAL at all!
        return cached_state, cached_manifest_meta, cached_wal_meta, cached_wal_offset

    if st_wal.st_ino != cached_wal_meta[0] or st_wal.st_size < cached_wal_offset:
        # WAL file was replaced or truncated
        return load_full(root)

    # Check for new records in WAL starting from cached_wal_offset
    res = decode_file_offset_mmap(wal_path, cached_wal_offset, True)
    if res is None:
        return load_full(root)
    
    new_records, valid_end, current_size = res
    if valid_end != current_size:
        # Torn tail needs repair!
        with wal_path.open("r+b") as stream:
            stream.truncate(valid_end)
            stream.flush()
            os.fsync(stream.fileno())
        current_size = valid_end

    if not new_records and valid_end == cached_wal_offset:
        # Only torn tail was truncated (or unchanged)
        st_wal = wal_path.stat()
        wal_meta = (st_wal.st_ino, current_size, st_wal.st_mtime_ns)
        return cached_state, cached_manifest_meta, wal_meta, valid_end

    # Validate all new records before mutating state!
    cur_seq = cached_state.seq
    for rec in new_records:
        validate_record_writes(cur_seq, rec)
        cur_seq = rec["sequence"]

    # Now apply to state
    for rec in new_records:
        cached_state.apply_record(rec)

    st_wal = wal_path.stat()
    wal_meta = (st_wal.st_ino, current_size, st_wal.st_mtime_ns)
    return cached_state, cached_manifest_meta, wal_meta, valid_end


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


def compact(root, state):
    generation = state.generation
    new = generation + 1
    entries = state.get_all_entries()
    durable_file(root / f"snapshot.{new}", encode({"sequence": state.seq, "entries": entries}))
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
