import bisect
from .errors import Closed


class Transaction:
    __slots__ = ("_store", "snapshot", "_db", "_keys", "_reads", "_ranges", "_writes", "_closed")

    def __init__(self, store, snapshot, db, keys):
        self._store = store
        self.snapshot = snapshot
        self._db = db
        self._keys = keys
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
        history = self._db.get(key)
        if history is None:
            return None
        if history[-1][0] <= self.snapshot:
            return history[-1][1]
        for v, val in reversed(history):
            if v <= self.snapshot:
                return val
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
        if limit == 0:
            return []
        if stop is not None and stop <= start:
            return []

        snap = self.snapshot

        if not self._writes:
            idx = bisect.bisect_left(self._keys, start)
            results = []
            keys = self._keys
            db = self._db

            for i in range(idx, len(keys)):
                k = keys[i]
                if stop is not None and k >= stop:
                    break
                history = db[k]
                if history[-1][0] <= snap:
                    val = history[-1][1]
                else:
                    val = None
                    for v, value in reversed(history):
                        if v <= snap:
                            val = value
                            break
                if val is not None:
                    results.append((k, val))
                    if limit is not None and len(results) >= limit:
                        break
            return results

        # If writes are present
        idx = bisect.bisect_left(self._keys, start)
        keys = self._keys
        db = self._db

        keys_in_range = []
        for i in range(idx, len(keys)):
            k = keys[i]
            if stop is not None and k >= stop:
                break
            keys_in_range.append(k)

        write_keys = [k for k in self._writes if k >= start and (stop is None or k < stop)]
        all_keys = sorted(set(keys_in_range) | set(write_keys))

        results = []
        for k in all_keys:
            if k in self._writes:
                val = self._writes[k]
            else:
                history = db[k]
                if history[-1][0] <= snap:
                    val = history[-1][1]
                else:
                    val = None
                    for v, value in reversed(history):
                        if v <= snap:
                            val = value
                            break
            if val is not None:
                results.append((k, val))
                if limit is not None and len(results) >= limit:
                    break
        return results

    def commit(self):
        self._check()
        try:
            if not self._writes:
                return self.snapshot
            return self._store._commit(self)
        finally:
            self._closed = True
            self._store._unregister_tx(self)

    def rollback(self):
        self._check()
        self._writes.clear()
        self._closed = True
        self._store._unregister_tx(self)
