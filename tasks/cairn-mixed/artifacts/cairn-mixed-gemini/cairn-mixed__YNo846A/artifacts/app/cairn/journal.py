"""The manifest is the publication point for a generation change."""
import bisect
import json
import os
import re
from pathlib import Path

from . import hooks
from .codec import (apply_record, decode_frames, durable_file, encode, integer,
                    object_fields, sync_directory, validate_snapshot, write_all)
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


class JournalState:
    def __init__(self, root):
        self.root = Path(root)
        self.generation = None
        self.manifest_stat = None

        self.base_seq = 0
        self.base_map = {}
        self.base_live_keys = []
        self.base_all_keys = []

        self.wal_ino = None
        self.wal_pos = 0
        self.wal_mtime = None

        self.seq = 0
        self.state = {}
        self.wal_overlay = {}
        self.wal_key_last_seq = {}
        self.wal_keys_sorted = []

    def refresh(self):
        """Called under LOCK. Checks for updates and validates WAL incrementally."""
        manifest_path = self.root / "MANIFEST"
        try:
            mstat = manifest_path.stat()
        except OSError as exc:
            raise Corruption("manifest missing") from exc

        curr_mstat = (mstat.st_ino, mstat.st_mtime_ns, mstat.st_size)

        # If manifest changed or not loaded yet
        if self.manifest_stat != curr_mstat:
            try:
                manifest_data = manifest_path.read_text(encoding="utf-8")
                manifest = json.loads(manifest_data)
                if not object_fields(manifest, ("generation",)) or not integer(manifest["generation"]):
                    raise Corruption("manifest schema")
                gen = manifest["generation"]
            except (OSError, ValueError, UnicodeError) as exc:
                raise Corruption("invalid manifest") from exc

            if self.generation != gen:
                # Full reload of generation
                self._load_generation(gen)
                self.manifest_stat = curr_mstat
                return

            self.manifest_stat = curr_mstat

        # Manifest didn't change generation; check wal
        wal_path = self.root / f"wal.{self.generation}"
        try:
            wstat = wal_path.stat()
        except OSError as exc:
            raise Corruption("wal missing") from exc

        # Check for inode change or truncation
        if self.wal_ino != wstat.st_ino or wstat.st_size < self.wal_pos:
            self._load_generation(self.generation)
            return

        if wstat.st_size == self.wal_pos and self.wal_mtime == wstat.st_mtime_ns:
            return  # Nothing changed

        # Read only new bytes
        to_read = wstat.st_size - self.wal_pos
        with wal_path.open("rb") as f:
            f.seek(self.wal_pos)
            raw = f.read(to_read)

        records, valid_end = decode_frames(raw, True)

        # Validate records against sequence and schema
        curr_seq = self.seq
        new_writes = []
        for record in records:
            if not object_fields(record, ("sequence", "writes")):
                raise Corruption("WAL fields")
            n = record["sequence"]
            writes = record["writes"]
            if not integer(n, 1) or n != curr_seq + 1 or type(writes) is not list or not writes:
                raise Corruption("WAL sequence/schema")
            prev = None
            for row in writes:
                if type(row) is not list or len(row) != 2:
                    raise Corruption("WAL write")
                key, val = row
                if (type(key) is not str or (val is not None and type(val) is not str)
                        or (prev is not None and key <= prev)):
                    raise Corruption("WAL write schema/order")
                prev = key
            new_writes.append((n, writes))
            curr_seq = n

        # All records valid, now commit them to in-memory state
        for n, writes in new_writes:
            for key, val in writes:
                self.state[key] = (n, val)
                self.wal_overlay[key] = (n, val)
                if key not in self.wal_key_last_seq:
                    bisect.insort(self.wal_keys_sorted, key)
                self.wal_key_last_seq[key] = n
        self.seq = curr_seq

        actual_valid_pos = self.wal_pos + valid_end
        if actual_valid_pos != wstat.st_size:
            with wal_path.open("r+b") as stream:
                stream.truncate(actual_valid_pos)
                stream.flush()
                os.fsync(stream.fileno())

        self.wal_pos = actual_valid_pos
        self.wal_mtime = wal_path.stat().st_mtime_ns

    def _load_generation(self, generation):
        snapshot_path = self.root / f"snapshot.{generation}"
        wal_path = self.root / f"wal.{generation}"
        try:
            snap_bytes = snapshot_path.read_bytes()
            objects, _ = decode_frames(snap_bytes, False)
            if len(objects) != 1:
                raise Corruption("snapshot frame count")
            base_seq, raw_base_state = validate_snapshot(objects[0])
            wal_bytes = wal_path.read_bytes()
            records, valid_end = decode_frames(wal_bytes, True)
        except (OSError, ValueError, UnicodeError) as exc:
            raise Corruption("unreadable published state") from exc

        # Deduplicate strings/tuples with previous base_map if available
        base_state = {}
        prev_map = self.base_map
        for k, (ver, val) in raw_base_state.items():
            prev = prev_map.get(k)
            if prev is not None and prev[0] == ver and prev[1] == val:
                base_state[k] = prev
            else:
                base_state[k] = (ver, val)

        state = dict(base_state)
        wal_overlay = {}
        wal_key_last_seq = {}
        curr_seq = base_seq
        for record in records:
            curr_seq = apply_record(state, curr_seq, record)
            n = record["sequence"]
            for key, val in record["writes"]:
                wal_overlay[key] = (n, val)
                wal_key_last_seq[key] = n

        if valid_end != len(wal_bytes):
            with wal_path.open("r+b") as stream:
                stream.truncate(valid_end)
                stream.flush()
                os.fsync(stream.fileno())

        # Successful load, update all state
        self.generation = generation
        self.base_seq = base_seq
        self.base_map = base_state
        self.base_live_keys = [k for k, (ver, val) in base_state.items() if val is not None]
        self.base_all_keys = list(base_state.keys())

        wstat = wal_path.stat()
        self.wal_ino = wstat.st_ino
        self.wal_pos = valid_end
        self.wal_mtime = wstat.st_mtime_ns

        self.seq = curr_seq
        self.state = state
        self.wal_overlay = wal_overlay
        self.wal_key_last_seq = wal_key_last_seq
        self.wal_keys_sorted = sorted(wal_key_last_seq.keys())

    def apply_own_commit(self, new_seq, writes):
        append(self.root, self.generation, new_seq, writes)
        wal_path = self.root / f"wal.{self.generation}"
        wstat = wal_path.stat()
        self.wal_pos = wstat.st_size
        self.wal_mtime = wstat.st_mtime_ns

        for k, v in writes.items():
            self.state[k] = (new_seq, v)
            self.wal_overlay[k] = (new_seq, v)
            if k not in self.wal_key_last_seq:
                bisect.insort(self.wal_keys_sorted, k)
            self.wal_key_last_seq[k] = new_seq
        self.seq = new_seq

    def apply_own_compact(self):
        compact(self.root, self.generation, self.seq, self.state)
        new = self.generation + 1
        self.generation = new
        self.base_seq = self.seq
        self.base_map = dict(self.state)
        self.base_live_keys = [k for k, (ver, val) in self.base_map.items() if val is not None]
        self.base_all_keys = list(self.base_map.keys())

        manifest_path = self.root / "MANIFEST"
        mstat = manifest_path.stat()
        self.manifest_stat = (mstat.st_ino, mstat.st_mtime_ns, mstat.st_size)

        wal_path = self.root / f"wal.{new}"
        wstat = wal_path.stat()
        self.wal_ino = wstat.st_ino
        self.wal_pos = 0
        self.wal_mtime = wstat.st_mtime_ns

        self.wal_overlay = {}
        self.wal_key_last_seq = {}
        self.wal_keys_sorted = []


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


def compact(root, generation, seq, state):
    new = generation + 1
    # Build payload without creating intermediate list of 3-element lists
    # Note: FORMAT.md: Entries are sorted by key, unique, and include tombstones.
    # We can serialize using standard json.dumps or piece-by-piece
    parts = ['{"sequence":', str(seq), ',"entries":[']
    first = True
    for key, (ver, val) in sorted(state.items()):
        if first:
            first = False
        else:
            parts.append(",")
        parts.append(json.dumps([key, ver, val], separators=(",", ":")))
    parts.append("]}")
    payload = "".join(parts).encode("utf-8")

    import struct
    import zlib
    frame = struct.pack(">II", len(payload), zlib.crc32(payload)) + payload

    durable_file(root / f"snapshot.{new}", frame)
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
