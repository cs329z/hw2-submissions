"""Durable state representation and transaction views."""
import bisect
from .errors import Conflict

CHUNK_SIZE = 128

class CommitChunk:
    __slots__ = ('commits', 'min_seq', 'max_seq', 'chunk_min', 'chunk_max', 'all_len_2', 'chunk_left_max', 'chunk_right_min')
    def __init__(self, commits):
        self.commits = commits
        self.min_seq = commits[0][0]
        self.max_seq = commits[-1][0]
        self.chunk_min = min(c[2] for c in commits)
        self.chunk_max = max(c[3] for c in commits)
        self.all_len_2 = all(len(c[1]) == 2 for c in commits)
        if self.all_len_2:
            self.chunk_left_max = max(c[1][0] for c in commits)
            self.chunk_right_min = min(c[1][1] for c in commits)
        else:
            self.chunk_left_max = None
            self.chunk_right_min = None


class DurableState:
    def __init__(self, generation, seq, base_keys, base_versions, base_values):
        self.generation = generation
        self.seq = seq
        self.base_keys = base_keys          # sorted list of str
        self.base_versions = base_versions  # list of int
        self.base_values = base_values      # list of str or None
        
        # Precompute indices of non-null values in base
        self.base_nonnull_indices = [i for i, v in enumerate(base_values) if v is not None]

        # history: key -> list of (seq, value)
        self.history = {}
        # commits: list of (seq, keys_tuple, min_key, max_key)
        self.commits = []
        # chunks: list of CommitChunk
        self.chunks = []

    def apply_record(self, record):
        n = record["sequence"]
        writes = record["writes"]
        min_key = writes[0][0]
        max_key = writes[-1][0]
        keys_only = tuple(w[0] for w in writes)
        self.commits.append((n, keys_only, min_key, max_key))
        if len(self.commits) % CHUNK_SIZE == 0:
            self.chunks.append(CommitChunk(self.commits[-CHUNK_SIZE:]))
        for key, value in writes:
            if key not in self.history:
                self.history[key] = []
            self.history[key].append((n, value))
        self.seq = n

    def prune(self, active_snapshots):
        sorted_active_snaps = sorted(set(active_snapshots))
        min_active = sorted_active_snaps[0] if sorted_active_snaps else self.seq

        # 1. Prune commits
        if self.commits and self.commits[0][0] <= min_active:
            left = 0
            right = len(self.commits)
            while left < right:
                mid = (left + right) // 2
                if self.commits[mid][0] <= min_active:
                    left = mid + 1
                else:
                    right = mid
            del self.commits[:left]
            # Rebuild chunks
            self.chunks = []
            num_commits = len(self.commits)
            for i in range(0, num_commits - (num_commits % CHUNK_SIZE), CHUNK_SIZE):
                self.chunks.append(CommitChunk(self.commits[i:i + CHUNK_SIZE]))

        # 2. Prune history
        for key, h in self.history.items():
            num_h = len(h)
            if num_h <= 1:
                continue
            
            needed = {num_h - 1}
            h_idx = 0
            for s in sorted_active_snaps:
                while h_idx + 1 < num_h and h[h_idx + 1][0] <= s:
                    h_idx += 1
                if h[h_idx][0] <= s:
                    needed.add(h_idx)
            
            if len(needed) < num_h:
                self.history[key] = [h[i] for i in sorted(needed)]

    def check_conflicts(self, snapshot, reads, writes, ranges):
        if not self.commits:
            return
        
        # Check if any commit has seq > snapshot
        if self.commits[-1][0] <= snapshot:
            return

        watched = reads | writes.keys()
        valid_ranges = [(st, sp) for st, sp in ranges if sp is None or st < sp]

        # 1. Check watched keys directly against history!
        # A key in watched conflicts if its latest seq in history > snapshot
        # (or if any version > snapshot). Since history is sorted by seq,
        # if the latest seq in history > snapshot, it's a conflict!
        if watched:
            for k in watched:
                h = self.history.get(k)
                if h and h[-1][0] > snapshot:
                    # Double check if any version > snapshot
                    # Actually h[-1][0] is the max version in history for key k!
                    raise Conflict(k)

        if not valid_ranges:
            return

        # 2. Check ranges against commits with seq > snapshot
        # Find starting chunk or commit index
        # First check full chunks
        chunk_idx = 0
        num_chunks = len(self.chunks)
        while chunk_idx < num_chunks and self.chunks[chunk_idx].max_seq <= snapshot:
            chunk_idx += 1

        for c_i in range(chunk_idx, num_chunks):
            chunk = self.chunks[c_i]
            # Can we skip the whole chunk for valid_ranges?
            # If all valid_ranges are completely outside chunk envelope, or straddle
            all_ranges_skip = True
            for st, sp in valid_ranges:
                if (sp is not None and chunk.chunk_min >= sp) or chunk.chunk_max < st:
                    continue
                if chunk.all_len_2 and sp is not None and chunk.chunk_left_max < st and chunk.chunk_right_min >= sp:
                    continue
                all_ranges_skip = False
                break

            if all_ranges_skip:
                continue

            # Need to inspect individual commits in chunk
            for seq, keys_list, min_k, max_k in chunk.commits:
                if seq <= snapshot:
                    continue
                for st, sp in valid_ranges:
                    if (sp is not None and min_k >= sp) or max_k < st:
                        continue
                    if len(keys_list) == 2 and sp is not None and min_k < st and max_k >= sp:
                        continue
                    lo = bisect.bisect_left(keys_list, st)
                    if lo < len(keys_list):
                        k = keys_list[lo]
                        if sp is None or k < sp:
                            raise Conflict(k)

        # Remaining commits not in chunks
        rem_start = num_chunks * CHUNK_SIZE
        num_commits = len(self.commits)
        if rem_start < num_commits:
            # Binary search in remaining commits for seq > snapshot
            left = rem_start
            right = num_commits
            while left < right:
                mid = (left + right) // 2
                if self.commits[mid][0] <= snapshot:
                    left = mid + 1
                else:
                    right = mid

            for i in range(left, num_commits):
                seq, keys_list, min_k, max_k = self.commits[i]
                for st, sp in valid_ranges:
                    if (sp is not None and min_k >= sp) or max_k < st:
                        continue
                    if len(keys_list) == 2 and sp is not None and min_k < st and max_k >= sp:
                        continue
                    lo = bisect.bisect_left(keys_list, st)
                    if lo < len(keys_list):
                        k = keys_list[lo]
                        if sp is None or k < sp:
                            raise Conflict(k)

    def get_at_seq(self, key, snapshot_seq):
        h = self.history.get(key)
        if h is not None:
            left = 0
            right = len(h)
            while left < right:
                mid = (left + right) // 2
                if h[mid][0] <= snapshot_seq:
                    left = mid + 1
                else:
                    right = mid
            idx = left - 1
            if idx >= 0:
                return h[idx]
        
        idx = bisect.bisect_left(self.base_keys, key)
        if idx < len(self.base_keys) and self.base_keys[idx] == key:
            return self.base_versions[idx], self.base_values[idx]
        return 0, None

    def scan_at_seq(self, snapshot_seq, writes, start="", stop=None, limit=None):
        if limit == 0:
            return []
        if stop is not None and stop <= start:
            return []

        idx_start = bisect.bisect_left(self.base_keys, start)
        if stop is None:
            idx_stop = len(self.base_keys)
        else:
            idx_stop = bisect.bisect_left(self.base_keys, stop)

        hist_keys = [k for k in self.history if k >= start and (stop is None or k < stop)]
        write_keys = [k for k in writes if k >= start and (stop is None or k < stop)]

        base_span = idx_stop - idx_start
        nn_start = bisect.bisect_left(self.base_nonnull_indices, idx_start)
        nn_stop = bisect.bisect_left(self.base_nonnull_indices, idx_stop)
        nn_count = nn_stop - nn_start

        if nn_count < base_span // 4:
            # Sparse path
            base_cand = [self.base_keys[self.base_nonnull_indices[i]] for i in range(nn_start, nn_stop)]
            all_cand = sorted(set(base_cand) | set(hist_keys) | set(write_keys))
            result = []
            for k in all_cand:
                if k in writes:
                    v = writes[k]
                else:
                    v = self.get_at_seq(k, snapshot_seq)[1]
                if v is not None:
                    result.append((k, v))
                    if limit is not None and len(result) >= limit:
                        break
            return result

        if not hist_keys and not write_keys:
            # Fast dense path
            result = []
            for i in range(idx_start, idx_stop):
                val = self.base_values[i]
                if val is not None:
                    result.append((self.base_keys[i], val))
                    if limit is not None and len(result) >= limit:
                        break
            return result

        other_keys = sorted(set(hist_keys) | set(write_keys))
        
        result = []
        i = idx_start
        j = 0
        n = idx_stop
        m = len(other_keys)

        def get_hist_or_base(k, base_val):
            h = self.history.get(k)
            if h is not None:
                left = 0
                right = len(h)
                while left < right:
                    mid = (left + right) // 2
                    if h[mid][0] <= snapshot_seq:
                        left = mid + 1
                    else:
                        right = mid
                idx = left - 1
                if idx >= 0:
                    return h[idx][1]
            return base_val

        while (i < n or j < m) and (limit is None or len(result) < limit):
            if i < n and j < m:
                bk = self.base_keys[i]
                ok = other_keys[j]
                if bk < ok:
                    if bk in writes:
                        v = writes[bk]
                    else:
                        v = get_hist_or_base(bk, self.base_values[i])
                    if v is not None:
                        result.append((bk, v))
                    i += 1
                elif bk > ok:
                    if ok in writes:
                        v = writes[ok]
                    else:
                        v = self.get_at_seq(ok, snapshot_seq)[1]
                    if v is not None:
                        result.append((ok, v))
                    j += 1
                else:
                    if bk in writes:
                        v = writes[bk]
                    else:
                        v = get_hist_or_base(bk, self.base_values[i])
                    if v is not None:
                        result.append((bk, v))
                    i += 1
                    j += 1
            elif i < n:
                bk = self.base_keys[i]
                if bk in writes:
                    v = writes[bk]
                else:
                    v = get_hist_or_base(bk, self.base_values[i])
                if v is not None:
                    result.append((bk, v))
                i += 1
            else:
                ok = other_keys[j]
                if ok in writes:
                    v = writes[ok]
                else:
                    v = self.get_at_seq(ok, snapshot_seq)[1]
                if v is not None:
                    result.append((ok, v))
                j += 1
        return result

    def get_all_entries(self):
        all_keys = sorted(set(self.base_keys) | set(self.history.keys()))
        entries = []
        for k in all_keys:
            ver, val = self.get_at_seq(k, self.seq)
            if ver > 0:
                entries.append([k, ver, val])
        return entries
