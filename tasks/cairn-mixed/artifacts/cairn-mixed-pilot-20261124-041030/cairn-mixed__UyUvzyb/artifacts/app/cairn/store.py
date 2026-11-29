import bisect
import fcntl
import json
import os
import re
from contextlib import contextmanager
from pathlib import Path

from . import hooks
from .codec import (
    decode_frames,
    decode_file_frames_iter,
    durable_file,
    encode,
    integer,
    object_fields,
    read_file_mmap,
    sync_directory,
    validate_snapshot,
    validate_wal_record,
    write_all,
)
from .errors import Closed, Conflict, Corruption
from .transaction import Transaction


class SnapshotView:
    __slots__ = ("base_keys", "base_dict", "base_live_keys", "overlay")

    def __init__(self, base_keys, base_dict, base_live_keys, overlay):
        self.base_keys = base_keys
        self.base_dict = base_dict
        self.base_live_keys = base_live_keys
        self.overlay = overlay  # dict: key -> (version, value)

    def get_version_value(self, key):
        if key in self.overlay:
            return self.overlay[key]
        return self.base_dict.get(key, (0, None))

    def get(self, key):
        return self.get_version_value(key)[1]


class Store:
    def __init__(self, directory):
        self.path = Path(directory)
        self.path.mkdir(parents=True, exist_ok=True)
        self._closed = False

        # Cached state
        self._manifest_stat = None  # (ino, mtime_ns, size)
        self._generation = None
        self._snapshot_stat = None  # (ino, mtime_ns, size)
        self._snapshot_seq = None
        self._base_dict = None
        self._base_keys = None
        self._base_live_keys = None

        self._wal_stat = None       # (ino, mtime_ns, size)
        self._wal_valid_bytes = 0
        self._wal_records = []      # list of (seq, sorted_write_keys)
        self._current_overlay = {}  # key -> (seq, value)
        self._current_seq = 0

        with self._locked():
            self._initialize()
            self._refresh()

    def _check(self):
        if self._closed:
            raise Closed("store closed")

    @contextmanager
    def _locked(self):
        self._check()
        with (self.path / "LOCK").open("a+b") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)

    def _initialize(self):
        manifest_path = self.path / "MANIFEST"
        if manifest_path.exists():
            return
        if any(p.name != "LOCK" for p in self.path.iterdir()):
            raise Corruption("manifest missing in nonempty store")
        durable_file(self.path / "snapshot.0", encode({"sequence": 0, "entries": []}))
        durable_file(self.path / "wal.0", b"")
        sync_directory(self.path)
        self._publish(0)

    def _publish(self, generation):
        durable_file(self.path / "MANIFEST.tmp", json.dumps({"generation": generation}).encode())
        os.replace(self.path / "MANIFEST.tmp", self.path / "MANIFEST")
        sync_directory(self.path)

    def _reset_cache(self):
        self._manifest_stat = None
        self._generation = None
        self._snapshot_stat = None
        self._snapshot_seq = None
        self._base_dict = None
        self._base_keys = None
        self._base_live_keys = None
        self._wal_stat = None
        self._wal_valid_bytes = 0
        self._wal_records = []
        self._current_overlay = {}
        self._current_seq = 0
        self._sorted_overlay_keys = None

    def _refresh(self):
        """Called under LOCK. Validates published state and incrementally syncs WAL."""
        manifest_path = self.path / "MANIFEST"
        try:
            st = manifest_path.stat()
            m_stat = (st.st_ino, st.st_mtime_ns, st.st_size)
        except OSError as exc:
            self._reset_cache()
            raise Corruption("missing manifest") from exc

        if self._manifest_stat != m_stat:
            try:
                raw = read_file_mmap(manifest_path)
                manifest = json.loads(raw.decode("utf-8"))
            except (OSError, ValueError, UnicodeError) as exc:
                self._reset_cache()
                raise Corruption("invalid manifest") from exc

            if not object_fields(manifest, ("generation",)) or not integer(manifest["generation"]):
                self._reset_cache()
                raise Corruption("manifest schema")
            new_generation = manifest["generation"]

            if self._generation != new_generation:
                self._reset_cache()
                self._generation = new_generation

            self._manifest_stat = m_stat

        gen = self._generation

        # Check snapshot
        snap_path = self.path / f"snapshot.{gen}"
        try:
            st = snap_path.stat()
            s_stat = (st.st_ino, st.st_mtime_ns, st.st_size)
        except OSError as exc:
            self._reset_cache()
            raise Corruption("missing snapshot") from exc

        if self._snapshot_stat != s_stat:
            try:
                raw_snap = read_file_mmap(snap_path)
                objects, pos = decode_frames(raw_snap, False)
                if len(objects) != 1 or pos != len(raw_snap):
                    raise Corruption("snapshot frame count")
                seq, base_dict, base_keys = validate_snapshot(objects[0])
            except Exception as exc:
                self._reset_cache()
                if isinstance(exc, Corruption):
                    raise
                raise Corruption("snapshot corrupted") from exc

            self._snapshot_stat = s_stat
            self._snapshot_seq = seq
            self._base_dict = base_dict
            self._base_keys = base_keys
            self._base_live_keys = [k for k in base_keys if base_dict[k][1] is not None]

            self._wal_stat = None
            self._wal_valid_bytes = 0
            self._wal_records = []
            self._current_overlay = {}
            self._current_seq = seq

        # Check WAL
        wal_path = self.path / f"wal.{gen}"
        try:
            st = wal_path.stat()
            w_stat = (st.st_ino, st.st_mtime_ns, st.st_size)
        except OSError as exc:
            self._reset_cache()
            raise Corruption("missing wal") from exc

        if self._wal_stat is not None:
            if self._wal_stat[0] != w_stat[0] or w_stat[2] < self._wal_valid_bytes:
                self._wal_stat = None
                self._wal_valid_bytes = 0
                self._wal_records = []
                self._current_overlay = {}
                self._current_seq = self._snapshot_seq

        if self._wal_stat != w_stat:
            curr_size = w_stat[2]
            if curr_size > self._wal_valid_bytes or self._wal_stat is None:
                try:
                    gen = decode_file_frames_iter(wal_path, self._wal_valid_bytes, True)
                    seq = self._current_seq
                    new_records = []
                    new_overlay_items = []
                    while True:
                        try:
                            record = next(gen)
                        except StopIteration as stop:
                            actual_valid_end = stop.value
                            break
                        seq, parsed = validate_wal_record(seq, record)
                        write_keys = [r[0] for r in parsed]
                        new_records.append((seq, write_keys))
                        for k, v in parsed:
                            new_overlay_items.append((k, seq, v))
                except Exception as exc:
                    self._reset_cache()
                    if isinstance(exc, Corruption):
                        raise
                    raise Corruption("wal corrupted") from exc

                if actual_valid_end != curr_size:
                    with wal_path.open("r+b") as stream:
                        stream.truncate(actual_valid_end)
                        stream.flush()
                        os.fsync(stream.fileno())
                    st = wal_path.stat()
                    w_stat = (st.st_ino, st.st_mtime_ns, st.st_size)

                self._wal_records.extend(new_records)
                for k, s, v in new_overlay_items:
                    self._current_overlay[k] = (s, v)
                self._current_seq = seq
                self._wal_valid_bytes = actual_valid_end

            self._wal_stat = w_stat

    def begin(self):
        with self._locked():
            self._refresh()
            seq = self._current_seq
            view = SnapshotView(self._base_keys, self._base_dict, self._base_live_keys, dict(self._current_overlay))
        return Transaction(self, seq, view)

    def _commit(self, transaction):
        with self._locked():
            self._refresh()
            snapshot_seq = transaction.snapshot
            watched = transaction._reads | transaction._writes.keys()
            ranges = [r for r in transaction._ranges if r[1] is None or r[0] < r[1]]

            # Binary search to find start index for seq > snapshot_seq
            start_idx = bisect.bisect_right(self._wal_records, snapshot_seq, key=lambda r: r[0])
            conflicting_records = self._wal_records[start_idx:]

            # 1. Check watched keys against current_overlay and base_dict
            for k in watched:
                if k in self._current_overlay:
                    ver = self._current_overlay[k][0]
                    if ver > snapshot_seq:
                        raise Conflict(k)
                elif k in self._base_dict:
                    ver = self._base_dict[k][0]
                    if ver > snapshot_seq:
                        raise Conflict(k)

            # 2. Check ranges
            if ranges:
                if len(conflicting_records) <= 32:
                    for seq, write_keys in conflicting_records:
                        for start, stop in ranges:
                            if write_keys[-1] < start:
                                continue
                            if stop is not None and write_keys[0] >= stop:
                                continue
                            n_wk = len(write_keys)
                            if n_wk <= 4:
                                for k in write_keys:
                                    if k >= start and (stop is None or k < stop):
                                        raise Conflict(k)
                            else:
                                idx = bisect.bisect_left(write_keys, start)
                                if idx < n_wk:
                                    k = write_keys[idx]
                                    if stop is None or k < stop:
                                        raise Conflict(k)
                else:
                    # When many commits have intervened, check sorted overlay keys in range
                    # Ensure _sorted_overlay_keys is up to date
                    if self._sorted_overlay_keys is None or len(self._sorted_overlay_keys) != len(self._current_overlay):
                        self._sorted_overlay_keys = sorted(self._current_overlay.keys())
                    sok = self._sorted_overlay_keys
                    for start, stop in ranges:
                        idx = bisect.bisect_left(sok, start)
                        n_sok = len(sok)
                        while idx < n_sok:
                            k = sok[idx]
                            if stop is not None and k >= stop:
                                break
                            ver = self._current_overlay[k][0]
                            if ver > snapshot_seq:
                                raise Conflict(k)
                            idx += 1

            # No conflict! Append to WAL
            new_seq = self._current_seq + 1
            frame = encode({"sequence": new_seq, "writes": sorted(transaction._writes.items())})
            wal_file = self.path / f"wal.{self._generation}"
            fd = os.open(wal_file, os.O_WRONLY | os.O_APPEND)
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

            # Update cache directly
            sorted_writes = sorted(transaction._writes.items())
            write_keys = [r[0] for r in sorted_writes]
            self._current_seq = new_seq
            self._wal_records.append((new_seq, write_keys))
            for k, v in sorted_writes:
                self._current_overlay[k] = (new_seq, v)
            self._wal_valid_bytes += len(frame)

            st = wal_file.stat()
            self._wal_stat = (st.st_ino, st.st_mtime_ns, st.st_size)

            return new_seq

    def compact(self):
        with self._locked():
            self._refresh()
            gen = self._generation
            new = gen + 1
            seq = self._current_seq

            merged_dict = dict(self._base_dict)
            for k, (ver, val) in self._current_overlay.items():
                merged_dict[k] = (ver, val)

            entries = [[k, ver, val] for k, (ver, val) in sorted(merged_dict.items())]
            durable_file(self.path / f"snapshot.{new}", encode({"sequence": seq, "entries": entries}))
            hooks.hit("compact.snapshot")
            durable_file(self.path / f"wal.{new}", b"")
            sync_directory(self.path)
            hooks.hit("compact.ready")
            self._publish(new)
            hooks.hit("compact.publish")

            keep = {f"snapshot.{new}", f"wal.{new}"}
            for path in self.path.iterdir():
                if path.name == "MANIFEST.tmp" or (re.fullmatch(r"(?:snapshot|wal)\.\d+", path.name)
                                                   and path.name not in keep):
                    path.unlink()
            sync_directory(self.path)
            hooks.hit("compact.cleanup")

            self._generation = new
            snap_path = self.path / f"snapshot.{new}"
            st = snap_path.stat()
            self._snapshot_stat = (st.st_ino, st.st_mtime_ns, st.st_size)
            self._snapshot_seq = seq
            self._base_dict = merged_dict
            self._base_keys = [e[0] for e in entries]
            self._base_live_keys = [e[0] for e in entries if e[2] is not None]

            wal_path = self.path / f"wal.{new}"
            st = wal_path.stat()
            self._wal_stat = (st.st_ino, st.st_mtime_ns, st.st_size)
            self._wal_valid_bytes = 0
            self._wal_records = []
            self._current_overlay = {}
            self._current_seq = seq

    def close(self):
        self._closed = True
