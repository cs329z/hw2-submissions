import bisect
import fcntl
import json
import operator
import os
import weakref
from contextlib import contextmanager
from pathlib import Path

from . import journal
from .codec import (decode_frames, integer, object_fields,
                    validate_snapshot, validate_wal_record)
from .errors import Closed, Conflict, Corruption
from .transaction import Transaction

_fst = operator.itemgetter(0)


class Store:
    def __init__(self, directory):
        self.path = Path(directory)
        self.path.mkdir(parents=True, exist_ok=True)
        self._closed = False
        self.generation = None
        self.seq = 0
        self.compaction_seq = 0
        self._manifest_stat = None
        self._snapshot_stat = None
        self._wal_stat = None
        self._wal_offset = 0

        self._entries = {}
        self._latest_state = {}
        self._live_keys = []
        self._is_live = set()

        self._commits_since_compaction = []
        self._modified_keys_cache = None
        self._modified_keys_cache_snapshot = None
        self._modified_keys_cache_upto = None

        self._active_transactions = weakref.WeakKeyDictionary()

        with self._locked():
            journal.initialize(self.path)
            self._refresh()

    def _check(self):
        if self._closed:
            raise Closed("store closed")

    @contextmanager
    def _locked(self):
        self._check()
        lock_path = self.path / "LOCK"
        with lock_path.open("a+b") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)

    def _refresh(self):
        manifest_path = self.path / "MANIFEST"
        try:
            m_stat = manifest_path.stat()
        except OSError as exc:
            raise Corruption("manifest missing or inaccessible") from exc

        m_ident = (m_stat.st_dev, m_stat.st_ino, m_stat.st_mtime_ns, m_stat.st_size)
        if m_ident != self._manifest_stat:
            try:
                raw_m = manifest_path.read_bytes()
                obj = json.loads(raw_m.decode("utf-8"))
                if not object_fields(obj, ("generation",)) or not integer(obj["generation"]):
                    raise Corruption("manifest schema")
                new_gen = obj["generation"]
            except (OSError, ValueError, UnicodeError) as exc:
                raise Corruption("invalid manifest") from exc

            if new_gen != self.generation:
                self._load_generation(new_gen, m_ident, m_stat)
                return
            else:
                self._manifest_stat = m_ident

        wal_path = self.path / f"wal.{self.generation}"
        try:
            w_stat = wal_path.stat()
        except OSError as exc:
            raise Corruption("wal missing") from exc

        w_ident = (w_stat.st_dev, w_stat.st_ino, w_stat.st_mtime_ns, w_stat.st_size)
        if self._wal_stat is not None:
            if w_stat.st_ino != self._wal_stat[1] or w_stat.st_size < self._wal_offset:
                self._load_generation(self.generation, self._manifest_stat, m_stat)
                return

        if w_stat.st_size > self._wal_offset:
            self._apply_wal_incremental(wal_path, w_stat)

    def _apply_wal_incremental(self, wal_path, wal_stat):
        with wal_path.open("r+b") as f:
            f.seek(self._wal_offset)
            raw = f.read(wal_stat.st_size - self._wal_offset)
            records, valid_end = decode_frames(raw, allow_tail=True)

            cur_seq = self.seq
            parsed = []
            for rec in records:
                cur_seq, writes = validate_wal_record(rec, cur_seq + 1)
                parsed.append((cur_seq, writes))

            if valid_end != len(raw):
                repair_end = self._wal_offset + valid_end
                f.truncate(repair_end)
                f.flush()
                os.fsync(f.fileno())

            for seq, writes in parsed:
                self._apply_commit_writes(seq, writes)

            self._wal_offset += valid_end
            self.seq = cur_seq
            w_stat = wal_path.stat()
            self._wal_stat = (w_stat.st_dev, w_stat.st_ino, w_stat.st_mtime_ns, w_stat.st_size)

    def _load_generation(self, generation, manifest_identity, manifest_stat):
        snap_path = self.path / f"snapshot.{generation}"
        try:
            raw_snap = snap_path.read_bytes()
            s_stat = snap_path.stat()
        except OSError as exc:
            raise Corruption(f"snapshot.{generation} missing") from exc

        snap_objs, snap_end = decode_frames(raw_snap, allow_tail=False)
        if len(snap_objs) != 1 or snap_end != len(raw_snap):
            raise Corruption("snapshot frame count")

        snap_seq, snap_entries = validate_snapshot(snap_objs[0])

        wal_path = self.path / f"wal.{generation}"
        try:
            w_stat = wal_path.stat()
        except OSError as exc:
            raise Corruption(f"wal.{generation} missing") from exc

        with wal_path.open("r+b") as f:
            raw_wal = f.read()
            records, valid_end = decode_frames(raw_wal, allow_tail=True)

            cur_seq = snap_seq
            parsed_wal = []
            for rec in records:
                cur_seq, writes = validate_wal_record(rec, cur_seq + 1)
                parsed_wal.append((cur_seq, writes))

            if valid_end != len(raw_wal):
                f.truncate(valid_end)
                f.flush()
                os.fsync(f.fileno())
                w_stat = wal_path.stat()

        self.generation = generation
        self._manifest_stat = manifest_identity
        self._snapshot_stat = (s_stat.st_dev, s_stat.st_ino, s_stat.st_mtime_ns, s_stat.st_size)
        self._wal_stat = (w_stat.st_dev, w_stat.st_ino, w_stat.st_mtime_ns, w_stat.st_size)
        self._wal_offset = valid_end
        self.compaction_seq = snap_seq
        self._commits_since_compaction = []
        self._modified_keys_cache = None

        if not self._active_transactions:
            self._entries = {k: (v, val) for k, (v, val) in snap_entries.items()}
            self._latest_state = snap_entries
            self._live_keys = [k for k, (v, val) in snap_entries.items() if val is not None]
            self._is_live = set(self._live_keys)
        else:
            self._latest_state = dict(snap_entries)
            for k, (v, val) in snap_entries.items():
                if k not in self._entries:
                    self._entries[k] = (v, val)
                else:
                    entry = self._entries[k]
                    latest_v = entry[-1][0] if type(entry) is list else entry[0]
                    if v > latest_v:
                        if type(entry) is tuple:
                            self._entries[k] = [entry, (v, val)]
                        else:
                            entry.append((v, val))
                            if len(entry) > 16:
                                self._prune_key(k)
            self._live_keys = [k for k, (v, val) in snap_entries.items() if val is not None]
            self._is_live = set(self._live_keys)

        self.seq = snap_seq
        for seq, writes in parsed_wal:
            self._apply_commit_writes(seq, writes)
            self.seq = seq

    def _apply_commit_writes(self, seq, writes):
        for key, value in writes:
            self._latest_state[key] = (seq, value)
            entry = self._entries.get(key)
            if entry is None:
                self._entries[key] = (seq, value)
            elif type(entry) is tuple:
                self._entries[key] = [entry, (seq, value)]
            else:
                entry.append((seq, value))
                if len(entry) > 16:
                    self._prune_key(key)

            if value is not None:
                if key not in self._is_live:
                    self._is_live.add(key)
                    bisect.insort(self._live_keys, key)
            else:
                if key in self._is_live:
                    self._is_live.remove(key)
                    idx = bisect.bisect_left(self._live_keys, key)
                    if idx < len(self._live_keys) and self._live_keys[idx] == key:
                        del self._live_keys[idx]

        keys_list = [k for k, _ in writes]
        self._commits_since_compaction.append((seq, keys_list))
        if self._modified_keys_cache is not None:
            if self._modified_keys_cache_upto == seq - 1:
                for k in keys_list:
                    idx = bisect.bisect_left(self._modified_keys_cache, k)
                    if idx >= len(self._modified_keys_cache) or self._modified_keys_cache[idx] != k:
                        self._modified_keys_cache.insert(idx, k)
                self._modified_keys_cache_upto = seq
            elif seq - self._modified_keys_cache_upto > 64:
                self._modified_keys_cache = None

    def _prune_key(self, key):
        entry = self._entries.get(key)
        if type(entry) is not list or len(entry) <= 8:
            return
        active_seqs = set(self._active_transactions.values())
        needed = {len(entry) - 1}
        for s in active_seqs:
            idx = bisect.bisect_right(entry, s, key=_fst) - 1
            if idx >= 0:
                needed.add(idx)
        new_entry = [entry[i] for i in sorted(needed)]
        if len(new_entry) == 1:
            self._entries[key] = new_entry[0]
        else:
            self._entries[key] = new_entry

    def get_at_snapshot(self, key, snapshot):
        entry = self._entries.get(key)
        if entry is None:
            return None
        if type(entry) is tuple:
            return entry[1] if entry[0] <= snapshot else None
        idx = bisect.bisect_right(entry, snapshot, key=_fst) - 1
        if idx >= 0:
            return entry[idx][1]
        return None

    def scan_at_snapshot(self, start, stop, limit, snapshot, writes):
        write_items = []
        if writes:
            write_items = sorted((k, v) for k, v in writes.items()
                                 if k >= start and (stop is None or k < stop))

        if snapshot == self.seq:
            start_idx = bisect.bisect_left(self._live_keys, start)
            end_idx = bisect.bisect_left(self._live_keys, stop) if stop is not None else len(self._live_keys)
            cand_keys = self._live_keys
            is_current = True
        else:
            mod_keys = self._get_modified_keys_in_range(snapshot, start, stop)
            start_idx = bisect.bisect_left(self._live_keys, start)
            end_idx = bisect.bisect_left(self._live_keys, stop) if stop is not None else len(self._live_keys)
            if not mod_keys:
                cand_keys = self._live_keys
                is_current = False
            else:
                cand_keys = sorted(set(self._live_keys[start_idx:end_idx]) | set(mod_keys))
                start_idx = 0
                end_idx = len(cand_keys)
                is_current = False

        result = []
        i = start_idx
        j = 0
        n_w = len(write_items)
        while i < end_idx or j < n_w:
            if j < n_w and (i >= end_idx or write_items[j][0] <= cand_keys[i]):
                wk, wv = write_items[j]
                j += 1
                if i < end_idx and cand_keys[i] == wk:
                    i += 1
                if wv is not None:
                    result.append((wk, wv))
                    if limit is not None and len(result) == limit:
                        break
            else:
                sk = cand_keys[i]
                i += 1
                if is_current:
                    sv = self._latest_state[sk][1]
                else:
                    sv = self.get_at_snapshot(sk, snapshot)
                if sv is not None:
                    result.append((sk, sv))
                    if limit is not None and len(result) == limit:
                        break
        return result

    def _get_modified_keys_in_range(self, snapshot, start, stop):
        if snapshot >= self.compaction_seq:
            commit_start = bisect.bisect_right(self._commits_since_compaction, snapshot, key=_fst)
            res = []
            for seq, keys in self._commits_since_compaction[commit_start:]:
                for k in keys:
                    if k >= start and (stop is None or k < stop):
                        res.append(k)
            return res
        else:
            return [k for k, (v, _) in self._latest_state.items()
                    if v > snapshot and k >= start and (stop is None or k < stop)]

    def _find_conflict_in_range(self, start, stop, snapshot):
        if stop is not None and stop <= start:
            return None

        if snapshot >= self.compaction_seq:
            commit_start = bisect.bisect_right(self._commits_since_compaction, snapshot, key=_fst)
            relevant = self._commits_since_compaction[commit_start:]
            if len(relevant) <= 64:
                for seq, keys in relevant:
                    for k in keys:
                        if k >= start and (stop is None or k < stop):
                            return k
                return None

            if self._modified_keys_cache_snapshot != snapshot or self._modified_keys_cache is None:
                all_k = set()
                for seq, keys in relevant:
                    all_k.update(keys)
                self._modified_keys_cache = sorted(all_k)
                self._modified_keys_cache_snapshot = snapshot
                self._modified_keys_cache_upto = self.seq

            cached = self._modified_keys_cache
            idx = bisect.bisect_left(cached, start)
            if idx < len(cached) and (stop is None or cached[idx] < stop):
                return cached[idx]

            if self._modified_keys_cache_upto < self.seq:
                n_start = bisect.bisect_right(self._commits_since_compaction, self._modified_keys_cache_upto, key=_fst)
                for seq, keys in self._commits_since_compaction[n_start:]:
                    for k in keys:
                        if k >= start and (stop is None or k < stop):
                            return k
            return None
        else:
            cand_keys = sorted(k for k, (v, _) in self._latest_state.items() if v > snapshot)
            idx = bisect.bisect_left(cand_keys, start)
            if idx < len(cand_keys) and (stop is None or cand_keys[idx] < stop):
                return cand_keys[idx]
            return None

    def begin(self):
        with self._locked():
            self._refresh()
            seq = self.seq
        t = Transaction(self, seq)
        self._active_transactions[t] = seq
        return t

    def _unregister_transaction(self, t):
        self._active_transactions.pop(t, None)

    def _commit(self, transaction):
        with self._locked():
            self._refresh()

            watched = set()
            if transaction._reads:
                watched.update(transaction._reads)
            if transaction._writes:
                watched.update(transaction._writes.keys())

            for key in watched:
                ent = self._latest_state.get(key)
                if ent is not None and ent[0] > transaction.snapshot:
                    raise Conflict(key)

            if transaction._ranges:
                for start, stop in transaction._ranges:
                    ck = self._find_conflict_in_range(start, stop, transaction.snapshot)
                    if ck is not None:
                        raise Conflict(ck)

            frame_len = journal.append(self.path, self.generation, self.seq + 1, transaction._writes)
            self._wal_offset += frame_len
            self._apply_commit_writes(self.seq + 1, sorted(transaction._writes.items()))
            self.seq += 1
            w_path = self.path / f"wal.{self.generation}"
            w_stat = w_path.stat()
            self._wal_stat = (w_stat.st_dev, w_stat.st_ino, w_stat.st_mtime_ns, w_stat.st_size)
            return self.seq

    def compact(self):
        with self._locked():
            self._refresh()
            journal.compact(self.path, self.generation, self.seq, self._latest_state)
            new_gen = self.generation + 1
            self.generation = new_gen
            self.compaction_seq = self.seq
            self._commits_since_compaction.clear()
            self._modified_keys_cache = None
            self._wal_offset = 0

            wal_path = self.path / f"wal.{new_gen}"
            w_stat = wal_path.stat()
            self._wal_stat = (w_stat.st_dev, w_stat.st_ino, w_stat.st_mtime_ns, w_stat.st_size)
            manifest_path = self.path / "MANIFEST"
            m_stat = manifest_path.stat()
            self._manifest_stat = (m_stat.st_dev, m_stat.st_ino, m_stat.st_mtime_ns, m_stat.st_size)
            snapshot_path = self.path / f"snapshot.{new_gen}"
            s_stat = snapshot_path.stat()
            self._snapshot_stat = (s_stat.st_dev, s_stat.st_ino, s_stat.st_mtime_ns, s_stat.st_size)

    def close(self):
        self._closed = True
