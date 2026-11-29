import fcntl
import gc
import json
import os
from contextlib import contextmanager
from pathlib import Path

from . import journal
from .codec import (decode_frames, integer, object_fields, validate_snapshot)
from .errors import Closed, Conflict, Corruption
from .state import StoreState
from .transaction import Transaction


class Store:
    def __init__(self, directory):
        self.path = Path(directory)
        self.path.mkdir(parents=True, exist_ok=True)
        self._lock_path = self.path / "LOCK"
        self._manifest_path = self.path / "MANIFEST"
        self._closed = False
        self._current_state = None
        self._active_txs = set()
        self._wal_offset = 0
        self._wal_ino = None
        self._wal_mtime_ns = None
        self._manifest_stat = None
        with self._locked():
            journal.initialize(self.path)
            self._load_full()

    def _check(self):
        if self._closed:
            raise Closed("store closed")

    @contextmanager
    def _locked(self):
        self._check()
        with self._lock_path.open("a+b") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)

    def _unregister_transaction(self, tx):
        self._active_txs.discard(tx)
        if tx._state is not None:
            tx._state.active_snaps[tx.snapshot] -= 1
            if tx._state.active_snaps[tx.snapshot] <= 0:
                del tx._state.active_snaps[tx.snapshot]
                tx._state.prune_history()

    def begin(self):
        with self._locked():
            self._refresh()
            state = self._current_state
            seq = state.seq
            state.active_snaps[seq] += 1
        tx = Transaction(self, state, seq)
        self._active_txs.add(tx)
        return tx

    def _commit(self, transaction):
        with self._locked():
            self._refresh()
            current = self._current_state
            watched = transaction._reads | set(transaction._writes.keys())
            for key in watched:
                v = current.entries.get(key, (0, None))[0]
                if v > transaction.snapshot:
                    raise Conflict(key)

            for start, stop in transaction._ranges:
                if stop is not None and stop <= start:
                    continue
                if transaction.snapshot == current.seq:
                    continue
                diff = current.seq - transaction.snapshot
                if diff <= 128:
                    for s in range(transaction.snapshot + 1, current.seq + 1):
                        for k in current.commit_log.get(s, ()):
                            if k >= start and (stop is None or k < stop):
                                raise Conflict(k)
                else:
                    conflict_key = current.check_range_conflict(transaction.snapshot, start, stop)
                    if conflict_key is not None:
                        raise Conflict(conflict_key)

            new_seq = current.seq + 1
            frame_len = journal.append(self.path, current.generation, new_seq, transaction._writes)
            self._wal_offset += frame_len
            wal_path = self.path / f"wal.{current.generation}"
            st = wal_path.stat()
            self._wal_mtime_ns = st.st_mtime_ns
            self._wal_ino = st.st_ino
            current.apply_commit(new_seq, sorted(transaction._writes.items()))
            return new_seq

    def compact(self):
        with self._locked():
            self._refresh()
            current = self._current_state
            generation = current.generation
            seq = current.seq
            new = generation + 1
            entries = [[key, version, value] for key, (version, value) in sorted(current.entries.items())]
            journal.compact(self.path, generation, seq, entries)
            del entries
            wal_path = self.path / f"wal.{new}"
            wal_stat = wal_path.stat()
            manifest_stat = self._manifest_path.stat()
            new_state = StoreState(new, seq, current.entries)
            self._current_state = new_state
            self._wal_offset = 0
            self._wal_ino = wal_stat.st_ino
            self._wal_mtime_ns = wal_stat.st_mtime_ns
            self._manifest_stat = (manifest_stat.st_ino, manifest_stat.st_mtime_ns, manifest_stat.st_size)
            del current
            gc.collect()

    def close(self):
        self._closed = True

    def _refresh(self):
        try:
            m_stat = self._manifest_path.stat()
        except OSError as exc:
            raise Corruption("manifest missing") from exc
        m_stat_tuple = (m_stat.st_ino, m_stat.st_mtime_ns, m_stat.st_size)

        if m_stat_tuple != self._manifest_stat:
            try:
                manifest_raw = self._manifest_path.read_text(encoding="utf-8")
                manifest = json.loads(manifest_raw)
                if not object_fields(manifest, ("generation",)) or not integer(manifest["generation"]):
                    raise Corruption("manifest schema")
            except (OSError, ValueError, UnicodeError) as exc:
                raise Corruption("manifest unreadable") from exc
            generation = manifest["generation"]
            if self._current_state is None or generation != self._current_state.generation:
                self._load_full()
                return
            self._manifest_stat = m_stat_tuple

        generation = self._current_state.generation
        wal_path = self.path / f"wal.{generation}"
        try:
            st = wal_path.stat()
        except OSError as exc:
            raise Corruption("wal missing") from exc

        if st.st_ino != self._wal_ino or st.st_size < self._wal_offset:
            self._load_full()
            return

        if st.st_size == self._wal_offset:
            if st.st_mtime_ns != self._wal_mtime_ns:
                self._load_full()
            return

        with wal_path.open("rb") as f:
            f.seek(self._wal_offset)
            new_raw = f.read()

        records, valid_end = decode_frames(new_raw, allow_tail=True)

        expected_seq = self._current_state.seq
        for r in records:
            if not object_fields(r, ("sequence", "writes")):
                raise Corruption("WAL fields")
            n, writes = r["sequence"], r["writes"]
            if not integer(n, 1) or n != expected_seq + 1 or type(writes) is not list or not writes:
                raise Corruption("WAL sequence/schema")
            previous = None
            for row in writes:
                if type(row) is not list or len(row) != 2:
                    raise Corruption("WAL write")
                key, value = row
                if (type(key) is not str or (value is not None and type(value) is not str)
                        or (previous is not None and key <= previous)):
                    raise Corruption("WAL write schema/order")
                previous = key
            expected_seq = n

        actual_valid_end = self._wal_offset + valid_end
        if valid_end != len(new_raw):
            with wal_path.open("r+b") as stream:
                stream.truncate(actual_valid_end)
                stream.flush()
                os.fsync(stream.fileno())
            st = wal_path.stat()

        for r in records:
            self._current_state.apply_commit(r["sequence"], r["writes"])

        self._wal_offset = actual_valid_end
        self._wal_ino = st.st_ino
        self._wal_mtime_ns = st.st_mtime_ns
        self._manifest_stat = m_stat_tuple

    def _load_full(self):
        try:
            manifest_raw = self._manifest_path.read_text(encoding="utf-8")
            manifest = json.loads(manifest_raw)
            if not object_fields(manifest, ("generation",)) or not integer(manifest["generation"]):
                raise Corruption("manifest schema")
            generation = manifest["generation"]
            manifest_stat = self._manifest_path.stat()

            snap_path = self.path / f"snapshot.{generation}"
            snap_raw = snap_path.read_bytes()
            objects, snap_end = decode_frames(snap_raw, False)
            if len(objects) != 1 or snap_end != len(snap_raw):
                raise Corruption("snapshot frame count")
            obj = objects[0]
            del objects
            del snap_raw
            seq, entries = validate_snapshot(obj)
            del obj

            wal_path = self.path / f"wal.{generation}"
            raw = wal_path.read_bytes()
            records, valid_end = decode_frames(raw, True)
            del raw

            check_seq = seq
            for record in records:
                if not object_fields(record, ("sequence", "writes")):
                    raise Corruption("WAL fields")
                n, writes = record["sequence"], record["writes"]
                if not integer(n, 1) or n != check_seq + 1 or type(writes) is not list or not writes:
                    raise Corruption("WAL sequence/schema")
                previous = None
                for row in writes:
                    if type(row) is not list or len(row) != 2:
                        raise Corruption("WAL write")
                    key, value = row
                    if (type(key) is not str or (value is not None and type(value) is not str)
                            or (previous is not None and key <= previous)):
                        raise Corruption("WAL write schema/order")
                    previous = key
                check_seq = n

        except (OSError, ValueError, UnicodeError) as exc:
            raise Corruption("unreadable published state") from exc

        wal_stat = wal_path.stat()
        if valid_end != wal_stat.st_size:
            with wal_path.open("r+b") as stream:
                stream.truncate(valid_end)
                stream.flush()
                os.fsync(stream.fileno())
            wal_stat = wal_path.stat()

        state = StoreState(generation, seq, entries)
        for record in records:
            state.apply_commit(record["sequence"], record["writes"])
        state.history.clear()

        self._current_state = state
        self._wal_offset = valid_end
        self._wal_ino = wal_stat.st_ino
        self._wal_mtime_ns = wal_stat.st_mtime_ns
        self._manifest_stat = (manifest_stat.st_ino, manifest_stat.st_mtime_ns, manifest_stat.st_size)
        gc.collect()
