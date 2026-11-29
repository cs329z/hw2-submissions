import bisect
import fcntl
import json
import os
from bisect import bisect_left, bisect_right
from contextlib import contextmanager
from pathlib import Path

from . import journal
from .codec import (decode_frames, integer, object_fields, parse_wal_record,
                    read_bytes_at, validate_snapshot)
from .errors import Closed, Conflict, Corruption
from .transaction import Transaction


class Store:
    def __init__(self, directory):
        self.path = Path(directory)
        self.path.mkdir(parents=True, exist_ok=True)
        self._closed = False
        self._generation = None
        self._sequence = 0
        self._entries = {}
        self._sorted_keys = []
        self._sorted_keys_set = set()
        self._snapshot_stat = None
        self._wal_stat = None
        self._wal_valid_offset = 0
        self._history = {}
        self._recent_commits = []
        self._open_txs = set()

        with self._locked():
            self._refresh()

    def _check(self):
        if self._closed:
            raise Closed("store closed")

    @contextmanager
    def _locked(self):
        self._check()
        # A fresh descriptor per operation avoids lock ownership shared by handles.
        with (self.path / "LOCK").open("a+b") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)

    def _read_manifest(self):
        manifest_file = self.path / "MANIFEST"
        if not manifest_file.exists():
            if any(p.name != "LOCK" for p in self.path.iterdir()):
                raise Corruption("manifest missing in nonempty store")
            journal.initialize(self.path)
        raw = read_bytes_at(manifest_file)
        try:
            manifest = json.loads(raw.decode("utf-8"))
            if not object_fields(manifest, ("generation",)) or not integer(manifest["generation"]):
                raise Corruption("manifest schema")
            return manifest["generation"]
        except (ValueError, UnicodeError, OSError) as exc:
            raise Corruption("unreadable manifest") from exc

    def _full_load(self, generation):
        snapshot_path = self.path / f"snapshot.{generation}"
        wal_path = self.path / f"wal.{generation}"

        if not snapshot_path.exists() or not wal_path.exists():
            raise Corruption("missing published files")

        snap_stat = os.stat(snapshot_path)
        wal_stat = os.stat(wal_path)

        snap_raw = read_bytes_at(snapshot_path)
        snap_objects, snap_end = decode_frames(snap_raw, False)
        if len(snap_objects) != 1 or snap_end != len(snap_raw):
            raise Corruption("snapshot frame count")
        seq, snap_entries = validate_snapshot(snap_objects[0])

        wal_raw = read_bytes_at(wal_path)
        records, valid_end = decode_frames(wal_raw, True)

        # Validate all records before modifying state or repairing
        parsed_records = []
        cur_seq = seq
        for record in records:
            cur_seq, parsed_writes = parse_wal_record(cur_seq, record)
            parsed_records.append((cur_seq, parsed_writes))

        if valid_end != len(wal_raw):
            with wal_path.open("r+b") as stream:
                stream.truncate(valid_end)
                stream.flush()
                os.fsync(stream.fileno())
            wal_stat = os.stat(wal_path)

        # Preserve versions for open transactions across generation change
        active_snaps = [t.snapshot for t in self._open_txs if not t._closed]
        min_active_snap = min(active_snaps) if active_snaps else None
        if min_active_snap is not None and self._entries:
            for k, (new_seq, new_val) in snap_entries.items():
                old_entry = self._entries.get(k)
                if old_entry is not None:
                    old_seq, old_val = old_entry
                    if old_seq < new_seq and min_active_snap < new_seq:
                        hist = self._history.setdefault(k, [])
                        if not hist or hist[-1][0] != old_seq:
                            hist.append((old_seq, old_val))
                elif min_active_snap < new_seq:
                    self._history.setdefault(k, []).append((0, None))

        self._generation = generation
        self._sequence = seq
        self._entries = snap_entries
        self._sorted_keys = sorted(snap_entries.keys())
        self._sorted_keys_set = set(snap_entries.keys())
        self._recent_commits = []

        # Apply WAL records one by one
        for r_seq, parsed_writes in parsed_records:
            self._apply_commit_internal(r_seq, parsed_writes)

        self._snapshot_stat = (snap_stat.st_ino, snap_stat.st_mtime_ns, snap_stat.st_size)
        self._wal_stat = (wal_stat.st_ino, wal_stat.st_mtime_ns, wal_stat.st_size)
        self._wal_valid_offset = valid_end
        self._prune_history()

    def _refresh(self):
        generation = self._read_manifest()
        if self._generation is None or generation != self._generation:
            self._full_load(generation)
            return

        snapshot_path = self.path / f"snapshot.{generation}"
        wal_path = self.path / f"wal.{generation}"

        if not snapshot_path.exists() or not wal_path.exists():
            raise Corruption("missing published files")

        snap_stat = os.stat(snapshot_path)
        cur_snap_stat = (snap_stat.st_ino, snap_stat.st_mtime_ns, snap_stat.st_size)
        if cur_snap_stat != self._snapshot_stat:
            self._full_load(generation)
            return

        wal_stat = os.stat(wal_path)
        if wal_stat.st_ino != self._wal_stat[0] or wal_stat.st_size < self._wal_valid_offset:
            self._full_load(generation)
            return

        if wal_stat.st_size == self._wal_valid_offset:
            if wal_stat.st_mtime_ns != self._wal_stat[1]:
                self._full_load(generation)
                return
            return

        new_bytes = read_bytes_at(wal_path, self._wal_valid_offset)
        records, valid_len = decode_frames(new_bytes, True)

        for record in records:
            seq, parsed_writes = parse_wal_record(self._sequence, record)
            self._apply_commit_internal(seq, parsed_writes)

        valid_end = self._wal_valid_offset + valid_len
        if valid_end != wal_stat.st_size:
            with wal_path.open("r+b") as stream:
                stream.truncate(valid_end)
                stream.flush()
                os.fsync(stream.fileno())
            wal_stat = os.stat(wal_path)

        self._wal_valid_offset = valid_end
        self._wal_stat = (wal_stat.st_ino, wal_stat.st_mtime_ns, wal_stat.st_size)

    def _apply_commit_internal(self, new_seq, parsed_writes):
        active_snaps = [t.snapshot for t in self._open_txs if not t._closed]
        min_active_snap = min(active_snaps) if active_snaps else None

        write_keys = []
        new_keys = []
        for key, val in parsed_writes:
            write_keys.append(key)
            old_entry = self._entries.get(key)
            if old_entry is None:
                new_keys.append(key)
                if min_active_snap is not None and min_active_snap < new_seq:
                    self._history.setdefault(key, []).append((0, None))
            else:
                old_seq, old_val = old_entry
                if min_active_snap is not None and min_active_snap < new_seq:
                    hist = self._history.setdefault(key, [])
                    if not hist or hist[-1][0] != old_seq:
                        hist.append((old_seq, old_val))
            self._entries[key] = (new_seq, val)

        if new_keys:
            for k in new_keys:
                if k not in self._sorted_keys_set:
                    self._sorted_keys_set.add(k)
                    bisect.insort(self._sorted_keys, k)

        self._sequence = new_seq
        self._recent_commits.append((new_seq, write_keys))
        if len(self._recent_commits) > 4096:
            self._recent_commits.pop(0)

        self._prune_history()

    def _prune_history(self):
        if not self._history:
            return
        active_snaps = sorted(set(t.snapshot for t in self._open_txs if not t._closed))
        if not active_snaps:
            self._history.clear()
            return

        to_delete = []
        for key, versions in self._history.items():
            needed_indices = set()
            for s in active_snaps:
                idx = bisect_right(versions, s, key=lambda x: x[0]) - 1
                if idx >= 0:
                    needed_indices.add(idx)
            if not needed_indices:
                to_delete.append(key)
            elif len(needed_indices) < len(versions):
                self._history[key] = [versions[i] for i in sorted(needed_indices)]

        for key in to_delete:
            del self._history[key]

    def _tx_closed(self, tx):
        self._open_txs.discard(tx)
        self._prune_history()

    def _get_as_of(self, key, snapshot):
        entry = self._entries.get(key)
        if entry is None:
            hist = self._history.get(key)
            if hist:
                idx = bisect_right(hist, snapshot, key=lambda x: x[0]) - 1
                if idx >= 0:
                    return hist[idx][1]
            return None
        cur_seq, cur_val = entry
        if cur_seq <= snapshot:
            return cur_val
        hist = self._history.get(key)
        if hist:
            idx = bisect_right(hist, snapshot, key=lambda x: x[0]) - 1
            if idx >= 0:
                return hist[idx][1]
        return None

    def _scan_as_of(self, snapshot, writes, start, stop, limit):
        if limit is not None and limit <= 0:
            return []

        idx = bisect_left(self._sorted_keys, start)

        if not writes:
            result = []
            for i in range(idx, len(self._sorted_keys)):
                k = self._sorted_keys[i]
                if stop is not None and k >= stop:
                    break
                v = self._get_as_of(k, snapshot)
                if v is not None:
                    result.append((k, v))
                    if limit is not None and len(result) == limit:
                        break
            return result

        write_keys = sorted(k for k in writes if k >= start and (stop is None or k < stop))
        result = []
        i = idx
        j = 0
        n_sorted = len(self._sorted_keys)
        n_writes = len(write_keys)

        while i < n_sorted or j < n_writes:
            k_store = self._sorted_keys[i] if i < n_sorted else None
            if k_store is not None and stop is not None and k_store >= stop:
                k_store = None
                i = n_sorted

            k_write = write_keys[j] if j < n_writes else None

            if k_store is None and k_write is None:
                break

            if k_write is None or (k_store is not None and k_store < k_write):
                k = k_store
                i += 1
                v = writes[k] if k in writes else self._get_as_of(k, snapshot)
            elif k_store is None or k_write < k_store:
                k = k_write
                j += 1
                v = writes[k]
            else:
                k = k_store
                i += 1
                j += 1
                v = writes[k]

            if v is not None:
                result.append((k, v))
                if limit is not None and len(result) == limit:
                    break

        return result

    def begin(self):
        with self._locked():
            self._refresh()
            tx = Transaction(self, self._sequence)
            self._open_txs.add(tx)
            return tx

    def _commit(self, transaction):
        with self._locked():
            self._refresh()
            snap = transaction.snapshot
            cur_seq = self._sequence
            if cur_seq > snap:
                can_use_recent = (self._recent_commits and
                                  self._recent_commits[0][0] <= snap + 1)
                if can_use_recent:
                    modified_keys = set()
                    for seq, keys in self._recent_commits:
                        if seq > snap:
                            modified_keys.update(keys)
                    for k in modified_keys:
                        if k in transaction._reads or k in transaction._writes:
                            raise Conflict(k)
                        for start, stop in transaction._ranges:
                            if k >= start and (stop is None or k < stop):
                                raise Conflict(k)
                else:
                    for k in transaction._reads:
                        entry = self._entries.get(k)
                        if entry is not None and entry[0] > snap:
                            raise Conflict(k)
                    for k in transaction._writes:
                        entry = self._entries.get(k)
                        if entry is not None and entry[0] > snap:
                            raise Conflict(k)
                    for start, stop in transaction._ranges:
                        idx = bisect_left(self._sorted_keys, start)
                        for i in range(idx, len(self._sorted_keys)):
                            k = self._sorted_keys[i]
                            if stop is not None and k >= stop:
                                break
                            if self._entries[k][0] > snap:
                                raise Conflict(k)

            new_seq = self._sequence + 1
            writes = sorted(transaction._writes.items())
            journal.append(self.path, self._generation, new_seq, writes)
            self._apply_commit_internal(new_seq, writes)
            wal_file = self.path / f"wal.{self._generation}"
            self._wal_valid_offset = os.path.getsize(wal_file)
            wal_stat = os.stat(wal_file)
            self._wal_stat = (wal_stat.st_ino, wal_stat.st_mtime_ns, wal_stat.st_size)
            return new_seq

    def compact(self):
        with self._locked():
            self._refresh()
            entries = [[k, self._entries[k][0], self._entries[k][1]] for k in self._sorted_keys]
            journal.compact(self.path, self._generation, self._sequence, entries)
            self._generation += 1
            snapshot_path = self.path / f"snapshot.{self._generation}"
            wal_path = self.path / f"wal.{self._generation}"
            snap_stat = os.stat(snapshot_path)
            wal_stat = os.stat(wal_path)
            self._snapshot_stat = (snap_stat.st_ino, snap_stat.st_mtime_ns, snap_stat.st_size)
            self._wal_stat = (wal_stat.st_ino, wal_stat.st_mtime_ns, wal_stat.st_size)
            self._wal_valid_offset = 0
            self._recent_commits.clear()
            self._prune_history()

    def close(self):
        self._closed = True
        self._open_txs.clear()
        self._history.clear()
