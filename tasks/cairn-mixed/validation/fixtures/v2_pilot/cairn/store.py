import bisect
import fcntl
import json
import os
import re
from contextlib import contextmanager
from pathlib import Path

from . import journal
from .codec import (decode_frames, integer, object_fields, read_bytes_mapped,
                    read_bytes_mapped_slice, validate_record,
                    validate_snapshot_full)
from .errors import Closed, Conflict, Corruption
from .transaction import Transaction


def prune_history_bisect(hist, active_snaps):
    if len(hist) <= 1 or not active_snaps:
        return [hist[-1]] if not active_snaps else hist
    needed = []
    for i in range(len(hist) - 1):
        v_curr = hist[i][0]
        v_next = hist[i + 1][0]
        idx = bisect.bisect_left(active_snaps, v_curr)
        if idx < len(active_snaps) and active_snaps[idx] < v_next:
            needed.append(hist[i])
    needed.append(hist[-1])
    return needed


class CommitChunk:
    __slots__ = ("min_seq", "max_seq", "min_key", "max_key", "commits")

    def __init__(self, seq, keys):
        self.min_seq = seq
        self.max_seq = seq
        self.min_key = keys[0]
        self.max_key = keys[-1]
        self.commits = [(seq, keys)]

    def add(self, seq, keys):
        self.max_seq = seq
        k0 = keys[0]
        k1 = keys[-1]
        if k0 < self.min_key:
            self.min_key = k0
        if k1 > self.max_key:
            self.max_key = k1
        self.commits.append((seq, keys))


class StoreCache:
    def __init__(self, root: Path):
        self.root = root
        self.ref_count = 0
        self.generation = None
        self.manifest_stat = None
        self.snapshot_stat = None
        self.wal_stat = None
        self.wal_valid_size = 0
        self.seq = 0
        self.db = {}      # key -> list of (version, value)
        self.keys = []    # sorted list of keys
        self.commit_chunks = []
        self.active_txs = set()

    def register_tx(self, tx):
        self.active_txs.add(tx)

    def unregister_tx(self, tx):
        self.active_txs.discard(tx)

    def _apply_records(self, parsed_records):
        active_snaps = sorted(tx.snapshot for tx in self.active_txs if not tx._closed)
        for seq, writes in parsed_records:
            writes_keys = []
            for k, v in writes:
                writes_keys.append(k)
                if k not in self.db:
                    bisect.insort(self.keys, k)
                    self.db[k] = [(seq, v)]
                else:
                    if not active_snaps:
                        self.db[k] = [(seq, v)]
                    else:
                        hist = self.db[k]
                        hist.append((seq, v))
                        if len(hist) > 2:
                            self.db[k] = prune_history_bisect(hist, active_snaps)

            if not self.commit_chunks or len(self.commit_chunks[-1].commits) >= 64:
                self.commit_chunks.append(CommitChunk(seq, writes_keys))
            else:
                self.commit_chunks[-1].add(seq, writes_keys)

            self.seq = seq

        if active_snaps:
            min_snap = active_snaps[0]
            prune_count = 0
            for chunk in self.commit_chunks:
                if chunk.max_seq <= min_snap:
                    prune_count += 1
                else:
                    break
            if prune_count > 0:
                self.commit_chunks = self.commit_chunks[prune_count:]
        else:
            self.commit_chunks.clear()

    def _reload_generation(self, gen):
        snap_path = self.root / f"snapshot.{gen}"
        wal_path = self.root / f"wal.{gen}"

        try:
            st_s = snap_path.stat()
            st_w = wal_path.stat()
        except OSError as exc:
            raise Corruption("published files missing") from exc

        raw_snap = read_bytes_mapped(snap_path)
        objects, valid_end = decode_frames(raw_snap, allow_tail=False)
        if len(objects) != 1 or valid_end != len(raw_snap):
            raise Corruption("snapshot frame count")

        seq, db, keys = validate_snapshot_full(objects[0])

        raw_wal = read_bytes_mapped(wal_path)
        wal_records, wal_valid_end = decode_frames(raw_wal, allow_tail=True)

        parsed_records = []
        cur_seq = seq
        for rec in wal_records:
            cur_seq, parsed_writes = validate_record(rec, cur_seq + 1)
            parsed_records.append((cur_seq, parsed_writes))

        if wal_valid_end != len(raw_wal):
            with wal_path.open("r+b") as stream:
                stream.truncate(wal_valid_end)
                stream.flush()
                os.fsync(stream.fileno())
            st_w = wal_path.stat()

        self.generation = gen
        self.snapshot_stat = (st_s.st_ino, st_s.st_mtime_ns, st_s.st_size)
        self.wal_stat = (st_w.st_ino, st_w.st_mtime_ns, wal_valid_end)
        self.wal_valid_size = wal_valid_end
        self.seq = seq
        self.db = db
        self.keys = keys
        self.commit_chunks = []

        if parsed_records:
            self._apply_records(parsed_records)

    def sync_with_disk(self):
        manifest_path = self.root / "MANIFEST"
        if not manifest_path.exists():
            if any(p.name != "LOCK" for p in self.root.iterdir()):
                raise Corruption("manifest missing in nonempty store")
            journal.initialize(self.root)
            self._reload_generation(0)
            st_m = manifest_path.stat()
            self.manifest_stat = (st_m.st_mtime_ns, st_m.st_size)
            return

        try:
            st_m = manifest_path.stat()
        except OSError as exc:
            raise Corruption("cannot stat manifest") from exc

        manifest_stat = (st_m.st_mtime_ns, st_m.st_size)
        manifest_changed = (manifest_stat != self.manifest_stat)

        if manifest_changed or self.generation is None:
            try:
                manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
            except (ValueError, UnicodeError, OSError) as exc:
                raise Corruption("unreadable manifest") from exc
            if not object_fields(manifest_data, ("generation",)) or not integer(manifest_data["generation"]):
                raise Corruption("manifest schema")
            new_gen = manifest_data["generation"]
            self.manifest_stat = manifest_stat
            if new_gen != self.generation:
                self._reload_generation(new_gen)
                return

        gen = self.generation
        snap_path = self.root / f"snapshot.{gen}"
        wal_path = self.root / f"wal.{gen}"

        try:
            st_s = snap_path.stat()
            st_w = wal_path.stat()
        except OSError as exc:
            raise Corruption("cannot stat published files") from exc

        curr_snap_stat = (st_s.st_ino, st_s.st_mtime_ns, st_s.st_size)
        curr_wal_stat = (st_w.st_ino, st_w.st_mtime_ns, st_w.st_size)

        if curr_snap_stat != self.snapshot_stat:
            self._reload_generation(gen)
            return

        wal_ino, wal_mtime, wal_size = curr_wal_stat
        cached_ino, cached_mtime, cached_size = self.wal_stat

        if (wal_ino != cached_ino or wal_size < self.wal_valid_size
                or (wal_size == self.wal_valid_size and wal_mtime != cached_mtime)):
            self._reload_generation(gen)
            return

        if wal_size == self.wal_valid_size:
            return

        new_bytes = read_bytes_mapped_slice(wal_path, self.wal_valid_size, wal_size - self.wal_valid_size)
        records, valid_end_in_chunk = decode_frames(new_bytes, allow_tail=True)

        cur_seq = self.seq
        parsed_records = []
        for rec in records:
            cur_seq, parsed_writes = validate_record(rec, cur_seq + 1)
            parsed_records.append((cur_seq, parsed_writes))

        if valid_end_in_chunk != len(new_bytes):
            repair_size = self.wal_valid_size + valid_end_in_chunk
            with wal_path.open("r+b") as stream:
                stream.truncate(repair_size)
                stream.flush()
                os.fsync(stream.fileno())
            st_w = wal_path.stat()
            wal_size = repair_size
            curr_wal_stat = (st_w.st_ino, st_w.st_mtime_ns, wal_size)

        self._apply_records(parsed_records)
        self.wal_valid_size = wal_size
        self.wal_stat = curr_wal_stat

    def validate_conflict(self, tx):
        watched = tx._reads | tx._writes.keys()
        for key in watched:
            hist = self.db.get(key)
            if hist is not None and hist[-1][0] > tx.snapshot:
                raise Conflict(key)

        if not tx._ranges:
            return

        for start, stop in tx._ranges:
            if stop is not None and stop <= start:
                continue

            covers = (self.commit_chunks and self.commit_chunks[0].min_seq <= tx.snapshot + 1)
            if covers:
                for chunk in self.commit_chunks:
                    if chunk.max_seq <= tx.snapshot:
                        continue
                    if chunk.max_key < start:
                        continue
                    if stop is not None and chunk.min_key >= stop:
                        continue
                    for seq, writes_keys in chunk.commits:
                        if seq <= tx.snapshot:
                            continue
                        if writes_keys[-1] < start:
                            continue
                        if stop is not None and writes_keys[0] >= stop:
                            continue
                        for k in writes_keys:
                            if k >= start and (stop is None or k < stop):
                                raise Conflict(k)
            else:
                idx = bisect.bisect_left(self.keys, start)
                for i in range(idx, len(self.keys)):
                    k = self.keys[i]
                    if stop is not None and k >= stop:
                        break
                    if self.db[k][-1][0] > tx.snapshot:
                        raise Conflict(k)

    def append(self, seq, writes):
        journal.append(self.root, self.generation, seq, writes)
        self._apply_records([(seq, writes)])
        wal_path = self.root / f"wal.{self.generation}"
        st_w = wal_path.stat()
        self.wal_valid_size = st_w.st_size
        self.wal_stat = (st_w.st_ino, st_w.st_mtime_ns, st_w.st_size)

    def compact(self):
        new_gen = self.generation + 1
        entries = [[k, self.db[k][-1][0], self.db[k][-1][1]] for k in self.keys]
        journal.compact(self.root, self.generation, self.seq, entries)
        self.generation = new_gen
        snap_path = self.root / f"snapshot.{new_gen}"
        wal_path = self.root / f"wal.{new_gen}"
        st_s = snap_path.stat()
        st_w = wal_path.stat()
        st_m = (self.root / "MANIFEST").stat()
        self.snapshot_stat = (st_s.st_ino, st_s.st_mtime_ns, st_s.st_size)
        self.wal_stat = (st_w.st_ino, st_w.st_mtime_ns, st_w.st_size)
        self.wal_valid_size = 0
        self.manifest_stat = (st_m.st_mtime_ns, st_m.st_size)
        self.commit_chunks.clear()


_CACHES = {}


def get_cache(path: Path) -> StoreCache:
    resolved = path.resolve()
    cache = _CACHES.get(resolved)
    if cache is None:
        cache = StoreCache(path)
        _CACHES[resolved] = cache
    return cache


class Store:
    def __init__(self, directory):
        self.path = Path(directory)
        self.path.mkdir(parents=True, exist_ok=True)
        self._closed = False
        self._lock_path = self.path / "LOCK"
        self._cache = get_cache(self.path)
        self._cache.ref_count += 1
        with self._locked():
            self._cache.sync_with_disk()

    def _check(self):
        if self._closed:
            raise Closed("store closed")

    @contextmanager
    def _locked(self):
        self._check()
        # A fresh descriptor per operation avoids lock ownership shared by handles.
        with self._lock_path.open("a+b") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)

    def begin(self):
        with self._locked():
            self._cache.sync_with_disk()
            tx = Transaction(self, self._cache.seq, self._cache.db, self._cache.keys)
            self._cache.register_tx(tx)
            return tx

    def _commit(self, transaction):
        with self._locked():
            self._cache.sync_with_disk()
            self._cache.validate_conflict(transaction)
            seq = self._cache.seq + 1
            writes = sorted(transaction._writes.items())
            self._cache.append(seq, writes)
            return seq

    def compact(self):
        with self._locked():
            self._cache.sync_with_disk()
            self._cache.compact()

    def close(self):
        if not self._closed:
            self._closed = True
            self._cache.ref_count -= 1
            if self._cache.ref_count <= 0:
                _CACHES.pop(self.path.resolve(), None)

    def _unregister_tx(self, tx):
        self._cache.unregister_tx(tx)
