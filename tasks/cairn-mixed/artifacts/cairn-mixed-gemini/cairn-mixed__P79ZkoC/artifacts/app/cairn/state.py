import bisect
from collections import Counter
import json
import os
from pathlib import Path
import re

from .codec import (
    apply_record, decode_frames, durable_file, encode, integer,
    object_fields, read_file_mmap, sync_directory, validate_snapshot
)
from .errors import Corruption


class SegmentTree:
    def __init__(self, arr):
        self.n = len(arr)
        self.tree = [0] * (2 * self.n)
        self.tree[self.n:2 * self.n] = arr
        for i in range(self.n - 1, 0, -1):
            left = self.tree[2 * i]
            right = self.tree[2 * i + 1]
            self.tree[i] = left if left > right else right

    def update(self, idx, val):
        i = idx + self.n
        self.tree[i] = val
        i //= 2
        while i > 0:
            left = self.tree[2 * i]
            right = self.tree[2 * i + 1]
            self.tree[i] = left if left > right else right
            i //= 2

    def query(self, l, r):
        if l > r or l < 0 or r >= self.n:
            return 0
        res = 0
        l += self.n
        r += self.n
        while l <= r:
            if l % 2 == 1:
                if self.tree[l] > res:
                    res = self.tree[l]
                l += 1
            if r % 2 == 0:
                if self.tree[r] > res:
                    res = self.tree[r]
                r -= 1
            l //= 2
            r //= 2
        return res

    def find_leaf(self, l, r, threshold):
        low, high = l, r
        while low < high:
            mid = (low + high) // 2
            if self.query(low, mid) > threshold:
                high = mid
            else:
                low = mid + 1
        return low


class StoreState:
    def __init__(self, root):
        self.root = Path(root)
        self.generation = None
        self.seq = 0
        # items: key -> (version, value)
        self.items = {}
        # history: key -> [(version, value), ...] sorted by version
        self.history = {}
        # all_keys: sorted list of keys in items
        self.all_keys = []
        # key_to_idx: key -> int
        self.key_to_idx = {}
        # tree: SegmentTree over all_keys
        self.tree = SegmentTree([])
        # new_keys: key -> (version, value) for keys added since last tree build
        self.new_keys = {}
        # live_keys: sorted list of keys where value is not None
        self.live_keys = []
        # active_snapshots: Counter of snapshot sequences of active transactions
        self.active_snapshots = Counter()
        # stats for cache coherence
        self.manifest_stat = None
        self.snapshot_stat = None
        self.wal_stat = None
        self.wal_offset = 0
        self.ops_since_prune = 0
        self.snapshot_entries = None  # retained for fast rollback to snapshot base if WAL truncated

    def register_snapshot(self, s):
        self.active_snapshots[s] += 1

    def unregister_snapshot(self, s):
        count = self.active_snapshots.get(s, 0)
        if count <= 1:
            self.active_snapshots.pop(s, None)
        else:
            self.active_snapshots[s] = count - 1

    def prune_history(self):
        if not self.history:
            return
        if not self.active_snapshots:
            self.history.clear()
            self.ops_since_prune = 0
            return

        active = sorted(self.active_snapshots.keys())
        keys_to_delete = []
        n_active = len(active)
        for key, versions in self.history.items():
            curr_v = self.items[key][0] if key in self.items else (self.new_keys[key][0] if key in self.new_keys else 10**18)
            needed = []
            n_v = len(versions)
            for i in range(n_v):
                v = versions[i][0]
                next_v = versions[i + 1][0] if i + 1 < n_v else curr_v
                idx = bisect.bisect_left(active, v)
                if idx < n_active and active[idx] < next_v:
                    needed.append(versions[i])
            if not needed:
                keys_to_delete.append(key)
            else:
                self.history[key] = needed

        for k in keys_to_delete:
            del self.history[k]
        self.ops_since_prune = 0

    def get_at_snapshot(self, key, snapshot):
        if key in self.new_keys:
            v, val = self.new_keys[key]
        elif key in self.items:
            v, val = self.items[key]
        else:
            return None

        if v <= snapshot:
            return val

        if key in self.history:
            versions = self.history[key]
            idx = bisect.bisect_right(versions, snapshot, key=lambda x: x[0]) - 1
            if idx >= 0:
                return versions[idx][1]

        return None

    def get_latest_version(self, key):
        if key in self.new_keys:
            return self.new_keys[key][0]
        if key in self.items:
            return self.items[key][0]
        return 0

    def range_has_conflict(self, start, stop, snapshot):
        if stop is not None and stop <= start:
            return False

        # Check segment tree over all_keys
        lo_idx = bisect.bisect_left(self.all_keys, start)
        hi_idx = bisect.bisect_left(self.all_keys, stop) if stop is not None else len(self.all_keys)
        if lo_idx < hi_idx:
            if self.tree.query(lo_idx, hi_idx - 1) > snapshot:
                return True

        # Check new_keys
        if self.new_keys:
            for k, (v, _) in self.new_keys.items():
                if v > snapshot and k >= start and (stop is None or k < stop):
                    return True

        return False

    def find_conflicting_key_in_range(self, start, stop, snapshot):
        # Check new_keys first
        if self.new_keys:
            for k, (v, _) in self.new_keys.items():
                if v > snapshot and k >= start and (stop is None or k < stop):
                    return k

        # Check tree
        lo_idx = bisect.bisect_left(self.all_keys, start)
        hi_idx = bisect.bisect_left(self.all_keys, stop) if stop is not None else len(self.all_keys)
        if lo_idx < hi_idx:
            leaf = self.tree.find_leaf(lo_idx, hi_idx - 1, snapshot)
            return self.all_keys[leaf]

        return start

    def scan_at_snapshot(self, start, stop, limit, snapshot, writes, sparse_live_keys):
        if limit is not None and limit <= 0:
            return []
        if stop is not None and stop <= start:
            return []

        # Sparse case
        if sparse_live_keys is not None:
            candidates = set(k for k in sparse_live_keys if k >= start and (stop is None or k < stop))
            for k in writes:
                if k >= start and (stop is None or k < stop):
                    candidates.add(k)
            result = []
            for k in sorted(candidates):
                if k in writes:
                    v = writes[k]
                else:
                    v = self.get_at_snapshot(k, snapshot)
                if v is not None:
                    result.append((k, v))
                    if limit is not None and len(result) == limit:
                        break
            return result

        # Dense case: merge all_keys and writes
        extra_writes = [k for k in writes if k >= start and (stop is None or k < stop)]
        extra_writes.sort()

        lo_idx = bisect.bisect_left(self.all_keys, start)
        n_keys = len(self.all_keys)
        n_writes = len(extra_writes)
        w_idx = 0
        idx = lo_idx

        result = []
        while idx < n_keys or w_idx < n_writes:
            if idx < n_keys and w_idx < n_writes:
                k1 = self.all_keys[idx]
                k2 = extra_writes[w_idx]
                if k1 < k2:
                    key = k1
                    idx += 1
                elif k2 < k1:
                    key = k2
                    w_idx += 1
                else:
                    key = k1
                    idx += 1
                    w_idx += 1
            elif idx < n_keys:
                key = self.all_keys[idx]
                idx += 1
            else:
                key = extra_writes[w_idx]
                w_idx += 1

            if stop is not None and key >= stop:
                break

            if key in writes:
                val = writes[key]
            else:
                val = self.get_at_snapshot(key, snapshot)

            if val is not None:
                result.append((key, val))
                if limit is not None and len(result) == limit:
                    break

        return result

    def apply_writes(self, seq, writes):
        # writes is list of (key, value)
        min_active = min(self.active_snapshots.keys()) if self.active_snapshots else seq + 1
        for key, value in writes:
            if key in self.new_keys:
                old_v, old_val = self.new_keys[key]
            elif key in self.items:
                old_v, old_val = self.items[key]
            else:
                old_v, old_val = None, None

            # Track history if needed by any active snapshot
            if old_v is not None and min_active <= seq:
                if key not in self.history:
                    self.history[key] = [(old_v, old_val)]
                else:
                    self.history[key].append((old_v, old_val))

            # Maintain live_keys
            if old_val is None and value is not None:
                bisect.insort(self.live_keys, key)
            elif old_val is not None and value is None:
                pos = bisect.bisect_left(self.live_keys, key)
                if pos < len(self.live_keys) and self.live_keys[pos] == key:
                    self.live_keys.pop(pos)

            # Update items & tree
            if key in self.key_to_idx:
                self.items[key] = (seq, value)
                self.tree.update(self.key_to_idx[key], seq)
            else:
                self.new_keys[key] = (seq, value)
                self.items[key] = (seq, value)

        self.seq = seq
        self.ops_since_prune += len(writes)

        if len(self.new_keys) >= 512:
            self.rebuild_tree()

        if self.ops_since_prune >= 256:
            self.prune_history()

    def rebuild_tree(self):
        self.all_keys = sorted(self.items.keys())
        self.key_to_idx = {k: i for i, k in enumerate(self.all_keys)}
        self.tree = SegmentTree([self.items[k][0] for k in self.all_keys])
        self.new_keys.clear()

    def reset_to_snapshot(self, state_dict, seq):
        self.seq = seq
        self.items = dict(state_dict)
        self.all_keys = list(state_dict.keys())
        self.key_to_idx = {k: i for i, k in enumerate(self.all_keys)}
        self.tree = SegmentTree([state_dict[k][0] for k in self.all_keys])
        self.new_keys = {}
        self.live_keys = [k for k, (ver, val) in state_dict.items() if val is not None]
        self.wal_offset = 0
        self.wal_stat = None
        self.ops_since_prune = 0

    def refresh(self):
        # Must be called under LOCK
        manifest_path = self.root / "MANIFEST"
        if not manifest_path.exists():
            if any(p.name != "LOCK" for p in self.root.iterdir()):
                raise Corruption("manifest missing in nonempty store")
            # Create new store
            durable_file(self.root / "snapshot.0", encode({"sequence": 0, "entries": []}))
            durable_file(self.root / "wal.0", b"")
            sync_directory(self.root)
            durable_file(self.root / "MANIFEST.tmp", json.dumps({"generation": 0}).encode())
            os.replace(self.root / "MANIFEST.tmp", self.root / "MANIFEST")
            sync_directory(self.root)

        try:
            m_stat = manifest_path.stat()
            m_stat_tuple = (m_stat.st_ino, m_stat.st_mtime_ns, m_stat.st_size)
        except OSError as exc:
            raise Corruption("cannot stat manifest") from exc

        need_manifest_read = (self.manifest_stat != m_stat_tuple)
        if need_manifest_read:
            try:
                manifest_raw = manifest_path.read_text(encoding="utf-8")
                manifest = json.loads(manifest_raw)
            except (OSError, ValueError, UnicodeError) as exc:
                raise Corruption("manifest unreadable") from exc
            if not object_fields(manifest, ("generation",)) or not integer(manifest["generation"]):
                raise Corruption("manifest schema")
            gen = manifest["generation"]
        else:
            gen = self.generation

        snapshot_path = self.root / f"snapshot.{gen}"
        try:
            s_stat = snapshot_path.stat()
            s_stat_tuple = (s_stat.st_ino, s_stat.st_mtime_ns, s_stat.st_size)
        except OSError as exc:
            raise Corruption("cannot stat snapshot") from exc

        need_snapshot_load = (self.generation != gen or self.snapshot_stat != s_stat_tuple)
        if need_snapshot_load:
            raw = read_file_mmap(snapshot_path)
            objects, _ = decode_frames(raw, False)
            if len(objects) != 1:
                raise Corruption("snapshot frame count")
            seq, entries = validate_snapshot(objects[0])
            self.generation = gen
            self.snapshot_stat = s_stat_tuple
            self.snapshot_entries = entries
            self.reset_to_snapshot(entries, seq)

        wal_path = self.root / f"wal.{gen}"
        try:
            w_stat = wal_path.stat()
            w_stat_tuple = (w_stat.st_ino, w_stat.st_mtime_ns, w_stat.st_size)
        except OSError as exc:
            raise Corruption("cannot stat wal") from exc

        if self.wal_stat == w_stat_tuple and not need_snapshot_load:
            self.manifest_stat = m_stat_tuple
            return

        # If WAL inode changed or size shrank below cached offset, reset to snapshot base
        if (self.wal_stat is not None and
                (w_stat_tuple[0] != self.wal_stat[0] or w_stat_tuple[2] < self.wal_offset)):
            self.reset_to_snapshot(self.snapshot_entries, self.seq)

        # Read incremental WAL from self.wal_offset
        file_size = w_stat_tuple[2]
        if file_size > self.wal_offset:
            raw = read_file_mmap(wal_path, offset=self.wal_offset)
            records, valid_end = decode_frames(raw, allow_tail=True)

            # Validate records without applying first
            curr_seq = self.seq
            parsed_records = []
            for rec in records:
                if not object_fields(rec, ("sequence", "writes")):
                    raise Corruption("WAL fields")
                n, writes = rec["sequence"], rec["writes"]
                if not integer(n, 1) or n != curr_seq + 1 or type(writes) is not list or not writes:
                    raise Corruption("WAL sequence/schema")
                parsed_writes = []
                prev_k = None
                for row in writes:
                    if type(row) is not list or len(row) != 2:
                        raise Corruption("WAL write")
                    k, v = row
                    if (type(k) is not str or (v is not None and type(v) is not str)
                            or (prev_k is not None and k <= prev_k)):
                        raise Corruption("WAL write schema/order")
                    parsed_writes.append((k, v))
                    prev_k = k
                parsed_records.append((n, parsed_writes))
                curr_seq = n

            # Handle torn tail truncation if needed
            new_offset = self.wal_offset + valid_end
            if new_offset != file_size:
                with open(wal_path, "r+b") as stream:
                    stream.truncate(new_offset)
                    stream.flush()
                    os.fsync(stream.fileno())
                # Re-stat after truncation
                w_stat = wal_path.stat()
                w_stat_tuple = (w_stat.st_ino, w_stat.st_mtime_ns, w_stat.st_size)

            # Now apply records
            for n, parsed_writes in parsed_records:
                self.apply_writes(n, parsed_writes)

            self.wal_offset = new_offset

        self.wal_stat = w_stat_tuple
        self.manifest_stat = m_stat_tuple
