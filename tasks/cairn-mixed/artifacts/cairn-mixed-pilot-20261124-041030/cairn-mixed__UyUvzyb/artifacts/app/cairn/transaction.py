import bisect
from .errors import Closed, Conflict


class Transaction:
    def __init__(self, store, snapshot_seq, snapshot_view):
        self._store = store
        self.snapshot = snapshot_seq
        self._view = snapshot_view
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
        return self._view.get(key)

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

        writes = self._writes
        overlay = self._view.overlay
        base_keys = self._view.base_keys
        base_dict = self._view.base_dict
        base_live_keys = self._view.base_live_keys

        # Fast path 1: no overlay and no writes
        if not writes and not overlay:
            # If base has many tombstones (e.g. sparse_visibility), use base_live_keys!
            # base_live_keys has only keys where value is not None.
            keys_to_use = base_live_keys if (base_live_keys is not None and len(base_live_keys) < len(base_keys) // 2) else base_keys
            base_i = bisect.bisect_left(keys_to_use, start)
            base_n = len(keys_to_use)
            res = []
            while base_i < base_n:
                k = keys_to_use[base_i]
                if stop is not None and k >= stop:
                    break
                v = base_dict[k][1]
                if v is not None:
                    res.append((k, v))
                    if limit is not None and len(res) == limit:
                        break
                base_i += 1
            return res

        # Fast path 2: base has many tombstones, but we have overlay / writes
        if base_live_keys is not None and len(base_live_keys) < len(base_keys) // 2:
            base_to_use = base_live_keys
        else:
            base_to_use = base_keys

        diff_keys = set()
        if writes:
            for k in writes:
                if k >= start and (stop is None or k < stop):
                    diff_keys.add(k)
        if overlay:
            for k in overlay:
                if k >= start and (stop is None or k < stop):
                    diff_keys.add(k)

        diff_sorted = sorted(diff_keys)
        diff_i = 0
        diff_n = len(diff_sorted)

        base_i = bisect.bisect_left(base_to_use, start)
        base_n = len(base_to_use)

        res = []
        while base_i < base_n or diff_i < diff_n:
            bk = base_to_use[base_i] if base_i < base_n else None
            if bk is not None and stop is not None and bk >= stop:
                bk = None
                base_i = base_n

            dk = diff_sorted[diff_i] if diff_i < diff_n else None

            if bk is None and dk is None:
                break

            if bk is not None and (dk is None or bk < dk):
                key = bk
                base_i += 1
                if writes and key in writes:
                    val = writes[key]
                elif overlay and key in overlay:
                    val = overlay[key][1]
                else:
                    val = base_dict[key][1]
            elif dk is not None and (bk is None or dk < bk):
                key = dk
                diff_i += 1
                if writes and key in writes:
                    val = writes[key]
                else:
                    val = overlay[key][1]
            else:  # bk == dk
                key = bk
                base_i += 1
                diff_i += 1
                if writes and key in writes:
                    val = writes[key]
                else:
                    val = overlay[key][1]

            if val is not None:
                res.append((key, val))
                if limit is not None and len(res) == limit:
                    break

        return res

    def commit(self):
        self._check()
        try:
            if not self._writes:
                return self.snapshot
            return self._store._commit(self)
        finally:
            self._closed = True

    def rollback(self):
        self._check()
        self._writes.clear()
        self._closed = True
