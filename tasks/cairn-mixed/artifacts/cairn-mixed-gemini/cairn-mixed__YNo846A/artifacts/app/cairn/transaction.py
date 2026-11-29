import bisect
from .errors import Closed


def _scan_stream(base_map, base_live_keys, overlay, writes, start, stop, limit):
    # Collect modified keys in range [start, stop)
    mod_keys = set()
    if overlay:
        for k in overlay:
            if k >= start and (stop is None or k < stop):
                mod_keys.add(k)
    if writes:
        for k in writes:
            if k >= start and (stop is None or k < stop):
                mod_keys.add(k)

    def get_val(k):
        if writes is not None and k in writes:
            return writes[k]
        if overlay is not None and k in overlay:
            return overlay[k][1]
        entry = base_map.get(k)
        return entry[1] if entry is not None else None

    # Candidate stream 1: sorted mod_keys with live values
    mod_live = sorted(k for k in mod_keys if get_val(k) is not None)

    # Candidate stream 2: base_live_keys (sorted)
    idx = bisect.bisect_left(base_live_keys, start)

    res = []
    i_mod = 0
    n_mod = len(mod_live)
    i_base = idx
    n_base = len(base_live_keys)

    while True:
        if limit is not None and len(res) == limit:
            break

        # Advance base stream past keys that are in mod_keys
        while i_base < n_base:
            k = base_live_keys[i_base]
            if stop is not None and k >= stop:
                i_base = n_base
                break
            if k in mod_keys:
                i_base += 1
            else:
                break

        has_base = (i_base < n_base)
        has_mod = (i_mod < n_mod)

        if not has_base and not has_mod:
            break

        if has_base and has_mod:
            kb = base_live_keys[i_base]
            km = mod_live[i_mod]
            if kb < km:
                res.append((kb, base_map[kb][1]))
                i_base += 1
            else:
                res.append((km, get_val(km)))
                i_mod += 1
        elif has_base:
            kb = base_live_keys[i_base]
            res.append((kb, base_map[kb][1]))
            i_base += 1
        else:
            km = mod_live[i_mod]
            res.append((km, get_val(km)))
            i_mod += 1

    return res


class Transaction:
    def __init__(self, store, snapshot, base_map, base_live_keys, overlay):
        self._store = store
        self.snapshot = snapshot
        self._base_map = base_map
        self._base_live_keys = base_live_keys
        self._overlay = overlay
        self._reads = set()
        self._ranges = []
        self._writes = {}
        self._closed = False

    def _check(self):
        self._store._check()
        if self._closed:
            raise Closed("transaction closed")

    def get(self, key):
        self._check()
        self._reads.add(key)
        if key in self._writes:
            return self._writes[key]
        if self._overlay is not None and key in self._overlay:
            return self._overlay[key][1]
        entry = self._base_map.get(key)
        if entry is not None:
            return entry[1]
        return None

    def put(self, key, value):
        self._check()
        self._writes[key] = value

    def delete(self, key):
        self._check()
        self._writes[key] = None

    def scan(self, start="", stop=None, limit=None):
        self._check()
        self._ranges.append((start, stop))
        if limit == 0 or (stop is not None and stop <= start):
            return []

        # Fast path: no local writes and no WAL overlay
        if not self._writes and not self._overlay:
            idx = bisect.bisect_left(self._base_live_keys, start)
            res = []
            for k in self._base_live_keys[idx:]:
                if stop is not None and k >= stop:
                    break
                res.append((k, self._base_map[k][1]))
                if limit is not None and len(res) == limit:
                    break
            return res

        return _scan_stream(
            self._base_map,
            self._base_live_keys,
            self._overlay,
            self._writes,
            start,
            stop,
            limit,
        )

    def commit(self):
        self._check()
        try:
            if not self._writes:
                return self.snapshot
            return self._store._commit(self)
        finally:
            self._closed = True

    def rollback(self):
        self._writes.clear()
        self._closed = True
