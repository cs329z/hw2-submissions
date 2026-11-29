import bisect
from collections import Counter


class StoreState:
    def __init__(self, generation, seq, entries, live_keys=None):
        self.generation = generation
        self.seq = seq
        self.entries = entries  # dict: key -> (version, value)
        self._live_keys = live_keys  # lazy
        self.history = {}       # dict: key -> list of (version, val)
        self.commit_log = {}    # dict: seq -> list of keys
        self.active_snaps = Counter()
        self.mod_cache = {}     # snap -> [base_sorted_list, recent_appended_list]

    @property
    def live_keys(self):
        if self._live_keys is None:
            self._live_keys = [k for k, (v, val) in self.entries.items() if val is not None]
        return self._live_keys

    def get(self, key, snapshot):
        entry = self.entries.get(key)
        if entry is not None:
            v, val = entry
            if v <= snapshot:
                return val
        versions = self.history.get(key)
        if versions:
            idx = bisect.bisect_right(versions, snapshot, key=lambda x: x[0]) - 1
            if idx >= 0:
                return versions[idx][1]
        return None

    def scan(self, start, stop, limit, snapshot):
        if snapshot == self.seq:
            lk = self.live_keys
            i = bisect.bisect_left(lk, start)
            res = []
            while i < len(lk) and (limit is None or len(res) < limit):
                k = lk[i]
                if stop is not None and k >= stop:
                    break
                res.append((k, self.entries[k][1]))
                i += 1
            return res

        if stop == start + "\0":
            val = self.get(start, snapshot)
            return [(start, val)] if val is not None else []

        candidates = {}
        lk = self.live_keys
        i = bisect.bisect_left(lk, start)
        while i < len(lk):
            k = lk[i]
            if stop is not None and k >= stop:
                break
            v, val = self.entries[k]
            if v <= snapshot:
                candidates[k] = val
            else:
                old_val = self.get(k, snapshot)
                if old_val is not None:
                    candidates[k] = old_val
            i += 1

        for k in self.history:
            if k not in candidates and k >= start and (stop is None or k < stop):
                old_val = self.get(k, snapshot)
                if old_val is not None:
                    candidates[k] = old_val

        res = sorted(candidates.items())
        return res if limit is None else res[:limit]

    def apply_commit(self, seq, writes):
        mod_keys = []
        has_lk = self._live_keys is not None
        for key, val in writes:
            mod_keys.append(key)
            entry = self.entries.get(key)
            if entry is not None:
                old_v, old_val = entry
                if old_v > 0:
                    if key not in self.history:
                        self.history[key] = []
                    self.history[key].append((old_v, old_val))
                if has_lk:
                    if old_val is None and val is not None:
                        bisect.insort(self._live_keys, key)
                    elif old_val is not None and val is None:
                        idx = bisect.bisect_left(self._live_keys, key)
                        if idx < len(self._live_keys) and self._live_keys[idx] == key:
                            self._live_keys.pop(idx)
            else:
                if has_lk and val is not None:
                    bisect.insort(self._live_keys, key)
            self.entries[key] = (seq, val)

        self.seq = seq
        self.commit_log[seq] = mod_keys
        if len(self.commit_log) > 256:
            min_keep = seq - 128
            self.commit_log = {s: ks for s, ks in self.commit_log.items() if s >= min_keep}

        if self.mod_cache:
            for snap, cache_entry in list(self.mod_cache.items()):
                base, recent = cache_entry
                recent.extend(mod_keys)
                if len(recent) > 128:
                    base.extend(recent)
                    base.sort()
                    cache_entry[0] = sorted(set(base))
                    cache_entry[1] = []

    def prune_history(self):
        if not self.history:
            self.mod_cache.clear()
            return
        if not self.active_snaps:
            self.history.clear()
            self.mod_cache.clear()
            return
        snaps = sorted(self.active_snaps.keys())
        for key, versions in list(self.history.items()):
            n = len(versions)
            needed = []
            for i, (v, val) in enumerate(versions):
                next_v = versions[i + 1][0] if i + 1 < n else float("inf")
                idx = bisect.bisect_left(snaps, v)
                if idx < len(snaps) and snaps[idx] < next_v:
                    needed.append((v, val))
            if needed:
                self.history[key] = needed
            else:
                del self.history[key]
        self.mod_cache = {s: v for s, v in self.mod_cache.items() if s in self.active_snaps}

    def check_range_conflict(self, snapshot, start, stop):
        cache_entry = self.mod_cache.get(snapshot)
        if cache_entry is None:
            base = sorted(k for k, (v, _) in self.entries.items() if v > snapshot)
            cache_entry = [base, []]
            self.mod_cache[snapshot] = cache_entry

        base, recent = cache_entry
        idx = bisect.bisect_left(base, start)
        if idx < len(base) and (stop is None or base[idx] < stop):
            return base[idx]
        for k in recent:
            if k >= start and (stop is None or k < stop):
                return k
        return None
